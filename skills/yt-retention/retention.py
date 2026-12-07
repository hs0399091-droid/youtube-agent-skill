
#!/usr/bin/env python3
"""
retention.py

Analyze a YouTube Studio audience-retention CSV export.

Examples:
    python3 retention.py retention.csv
    python3 retention.py retention.csv --duration 600
    python3 retention.py retention.csv --transcript transcript.srt
    python3 retention.py retention.csv --duration 600 --json

This tool reports possible hook loss, steep drops, and gradual decline.
It does not prove why viewers left.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path


def number(value):
    """Convert a CSV cell into a number when possible."""
    if value is None:
        return None

    value = str(value).strip().replace("%", "").replace(",", "")

    try:
        result = float(value)
    except ValueError:
        return None

    return result if result >= 0 else None


def load_csv(path):
    """Read numeric position and retention columns from a CSV."""
    rows = []

    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
        errors="replace"
    ) as file:
        reader = csv.reader(file)

        for row in reader:
            values = [number(cell) for cell in row]
            values = [value for value in values if value is not None]

            if len(values) >= 2:
                position, retention = values[0], values[1]

                if retention <= 100:
                    rows.append((position, retention))

    # Sort by video position and remove duplicate positions.
    rows.sort(key=lambda item: item[0])

    cleaned = []
    seen = set()

    for position, retention in rows:
        if position not in seen:
            cleaned.append((position, retention))
            seen.add(position)

    return cleaned


def load_transcript(path):
    """Read SRT or VTT subtitle cues without external dependencies."""
    content = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    timestamp_pattern = re.compile(
        r"(\d{2}:\d{2}:\d{2}[,.]\d{3})"
        r"\s*-->\s*"
        r"(\d{2}:\d{2}:\d{2}[,.]\d{3})"
    )

    def to_seconds(value):
        value = value.replace(",", ".")
        hours, minutes, seconds = value.split(":")
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    cues = []
    i = 0

    while i < len(lines):
        match = timestamp_pattern.search(lines[i])

        if not match:
            i += 1
            continue

        start = to_seconds(match.group(1))
        end = to_seconds(match.group(2))
        i += 1

        text_lines = []

        while i < len(lines) and not timestamp_pattern.search(lines[i]):
            line = lines[i].strip()
            if line and line.upper() != "WEBVTT":
                text_lines.append(line)
            i += 1

        text = re.sub(r"<[^>]+>", "", " ".join(text_lines)).strip()

        if end > start and text:
            cues.append({
                "start": start,
                "end": end,
                "text": text
            })

    return cues


def analyze(rows, duration=None):
    """Calculate hook loss, possible cliffs, and middle decline."""
    positions = [row[0] for row in rows]
    retention = [row[1] for row in rows]

    # A percentage axis usually runs from 0 to 100.
    percentage_axis = max(positions) <= 100.5

    if percentage_axis and duration:
        def to_seconds(position):
            return position / 100 * duration
    elif not percentage_axis:
        def to_seconds(position):
            return position
    else:
        def to_seconds(position):
            return None

    start = retention[0]
    end = retention[-1]

    if percentage_axis:
        cutoff = 30 / duration * 100 if duration else 10
    else:
        cutoff = 30

    hook_values = [
        value
        for position, value in rows
        if position <= cutoff
    ]

    hook_end = hook_values[-1] if hook_values else start
    hook_loss = max(0, start - hook_end)

    drops = []

    for index in range(1, len(rows)):
        previous_position, previous_value = rows[index - 1]
        current_position, current_value = rows[index]

        span = current_position - previous_position

        if span <= 0:
            continue

        loss = previous_value - current_value

        drops.append({
            "from": previous_position,
            "to": current_position,
            "lost": loss,
            "rate": loss / span,
            "at_seconds": to_seconds(previous_position)
        })

    # A cliff is a relatively steep drop between adjacent data points.
    cliffs = sorted(
        [drop for drop in drops if drop["lost"] > 0.8],
        key=lambda item: item["rate"],
        reverse=True
    )[:5]

    middle_drops = [
        drop["lost"]
        for drop in drops
        if drop["from"] > cutoff
    ]

    slide = (
        sum(middle_drops) / len(middle_drops)
        if middle_drops else 0
    )

    return {
        "points": len(rows),
        "start": round(start, 2),
        "end": round(end, 2),
        "hook_loss": round(hook_loss, 2),
        "hook_cutoff": round(cutoff, 2),
        "percentage_axis": percentage_axis,
        "duration": duration,
        "cliffs": [
            {
                "from": round(item["from"], 2),
                "to": round(item["to"], 2),
                "lost": round(item["lost"], 2),
                "at_seconds": (
                    round(item["at_seconds"], 1)
                    if item["at_seconds"] is not None else None
                )
            }
            for item in cliffs
        ],
        "slide_per_interval": round(slide, 3)
    }


def add_transcript_context(report, transcript_path):
    """Attach nearby subtitle text to cliff timestamps when possible."""
    cues = load_transcript(transcript_path)
    said = {}

    for cliff in report["cliffs"]:
        timestamp = cliff["at_seconds"]

        if timestamp is None:
            continue

        nearby = [
            cue["text"]
            for cue in cues
            if cue["start"] <= timestamp + 4
            and cue["end"] >= timestamp - 4
        ]

        said[str(cliff["from"])] = " ".join(nearby)[:300]

    report["said"] = said


def main():
    parser = argparse.ArgumentParser(
        description="Analyze a YouTube audience-retention CSV."
    )

    parser.add_argument("file", help="Path to retention CSV")
    parser.add_argument(
        "--duration",
        type=float,
        help="Video duration in seconds"
    )
    parser.add_argument(
        "--transcript",
        help="Optional SRT or VTT transcript"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON output"
    )

    args = parser.parse_args()

    csv_path = Path(args.file)

    if not csv_path.is_file():
        parser.error(f"CSV file not found: {csv_path}")

    if args.duration is not None and args.duration <= 0:
        parser.error("--duration must be greater than zero")

    transcript_path = None

    if args.transcript:
        transcript_path = Path(args.transcript)

        if not transcript_path.is_file():
            parser.error(f"Transcript file not found: {transcript_path}")

    try:
        rows = load_csv(csv_path)

        if len(rows) < 2:
            raise ValueError(
                "Could not read at least two valid data points from the CSV."
            )

        report = analyze(rows, args.duration)

        if transcript_path:
            add_transcript_context(report, transcript_path)

    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"\nFile: {csv_path}")
    print(f"Data points: {report['points']}")
    print(
        f"Retention: {report['start']:.1f}% -> "
        f"{report['end']:.1f}%"
    )

    print(
        f"\nHOOK LOSS: {report['hook_loss']:.1f}% "
        "(opening section)"
    )

    print("Note: Compare with similar videos; there is no universal healthy value.")

    print("\nCLIFFS: Possible steep drops")

    if not report["cliffs"]:
        print("  No drops above the detection threshold.")
    else:
        for cliff in report["cliffs"]:
            if cliff["at_seconds"] is not None:
                where = f"{cliff['at_seconds']:.1f}s"
            else:
                where = f"position {cliff['from']:.1f}"

            print(
                f"  -{cliff['lost']:.1f}% near {where}"
            )

            text = report.get("said", {}).get(str(cliff["from"]))

            if text:
                print(f"    Transcript: {text}")

    print(
        f"\nSLIDE: {report['slide_per_interval']:.3f}% "
        "average loss per data interval in the middle."
    )

    print(
        "\nThese are possible patterns, not proof of why viewers left. "
        "Review the video before deciding what to change."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
