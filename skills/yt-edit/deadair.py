
#!/usr/bin/env python3
"""
deadair.py

Creates conservative edit suggestions from an SRT, VTT, or Whisper JSON
transcript. It does not edit video or audio files.

Usage:
    python deadair.py transcript.srt
    python deadair.py transcript.vtt --floor 0.35
    python deadair.py transcript.json --json
"""

import argparse
import json
import re
import sys
from pathlib import Path


# Only clearly non-semantic filler sounds are included.
FILLERS = {
    "um", "umm", "uh", "uhh", "erm", "er",
    "hmm", "hmmm", "अं", "उम्म"
}

TIMESTAMP_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[,.]\d{3})"
    r"\s*-->\s*"
    r"(?P<end>\d{2}:\d{2}:\d{2}[,.]\d{3})"
)


def timestamp_to_seconds(value):
    """Convert HH:MM:SS,mmm or HH:MM:SS.mmm into seconds."""
    value = value.replace(",", ".")
    hours, minutes, seconds = value.split(":")
    return (
        int(hours) * 3600
        + int(minutes) * 60
        + float(seconds)
    )


def clean_text(text):
    """Remove common subtitle formatting and normalize whitespace."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\{\\.*?\}", " ", text)
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_words(text):
    """
    Keep Unicode letters and numbers, including Hindi characters.
    This is text matching, not language understanding.
    """
    words = []
    current = []

    for char in text.casefold():
        if char.isalnum():
            current.append(char)
        elif current:
            words.append("".join(current))
            current = []

    if current:
        words.append("".join(current))

    return words


def parse_srt_vtt(content):
    """Read subtitle cues from SRT or VTT text."""
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    segments = []
    i = 0

    while i < len(lines):
        match = TIMESTAMP_RE.search(lines[i])

        if not match:
            i += 1
            continue

        start = timestamp_to_seconds(match.group("start"))
        end = timestamp_to_seconds(match.group("end"))
        i += 1

        text_lines = []
        while i < len(lines) and not TIMESTAMP_RE.search(lines[i]):
            line = lines[i].strip()
            if line and line.upper() != "WEBVTT":
                text_lines.append(line)
            i += 1

        text = clean_text(" ".join(text_lines))

        if end > start and text:
            segments.append({
                "start": start,
                "end": end,
                "text": text
            })

    return segments


def parse_whisper_json(content):
    """Read common Whisper JSON segment formats."""
    data = json.loads(content)

    if isinstance(data, list):
        raw_segments = data
    elif isinstance(data, dict):
        raw_segments = data.get("segments", [])
    else:
        raise ValueError("Unsupported Whisper JSON format.")

    if not isinstance(raw_segments, list):
        raise ValueError("JSON 'segments' must be a list.")

    segments = []

    for item in raw_segments:
        if not isinstance(item, dict):
            continue

        try:
            start = float(item["start"])
            end = float(item["end"])
            text = clean_text(str(item.get("text", "")))
        except (KeyError, TypeError, ValueError):
            continue

        if start >= 0 and end > start and text:
            segments.append({
                "start": start,
                "end": end,
                "text": text
            })

    return segments


def load_segments(path):
    """Load SRT, VTT, or JSON based on file extension."""
    suffix = path.suffix.lower()
    content = path.read_text(encoding="utf-8-sig")

    if suffix == ".json":
        return parse_whisper_json(content)

    if suffix in {".srt", ".vtt"}:
        return parse_srt_vtt(content)

    raise ValueError("Use an .srt, .vtt, or .json transcript file.")


def find_filler_suggestions(segments):
    suggestions = []

    for segment in segments:
        words = normalize_words(segment["text"])

        if words and all(word in FILLERS for word in words):
            suggestions.append({
                "kind": "FILLER",
                "start": round(segment["start"], 3),
                "end": round(segment["end"], 3),
                "text": segment["text"],
                "reason": "Possible filler-only subtitle cue; review before editing."
            })

    return suggestions


def find_dead_air_suggestions(segments, floor):
    suggestions = []

    ordered = sorted(segments, key=lambda item: item["start"])

    for current, following in zip(ordered, ordered[1:]):
        gap = following["start"] - current["end"]

        if gap >= floor:
            # Keep a small amount of breathing room around speech.
            start = current["end"] + min(0.15, gap / 4)
            end = following["start"] - min(0.15, gap / 4)

            if end > start:
                suggestions.append({
                    "kind": "DEAD_AIR",
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "text": "",
                    "reason": f"Speech gap of {gap:.2f} seconds; review before cutting."
                })

    return suggestions


def find_repeat_suggestions(segments):
    """
    Flag possible repeated openings for manual review.
    Never treat this text match as proof that a cut is needed.
    """
    suggestions = []
    ordered = sorted(segments, key=lambda item: item["start"])

    for previous, current in zip(ordered, ordered[1:]):
        previous_words = normalize_words(previous["text"])
        current_words = normalize_words(current["text"])

        if len(previous_words) < 4 or len(current_words) < 4:
            continue

        previous_start = previous_words[:5]
        current_start = current_words[:5]

        if previous_start == current_start:
            suggestions.append({
                "kind": "REPEAT_REVIEW",
                "start": round(current["start"], 3),
                "end": round(current["end"], 3),
                "text": current["text"],
                "reason": "Possible repeated sentence opening; check the video manually."
            })

    return suggestions


def merge_intervals(suggestions):
    """Merge overlapping suggestion intervals for duration calculation."""
    intervals = []

    for item in suggestions:
        start = item["start"]
        end = item["end"]

        if end > start:
            intervals.append((start, end))

    intervals.sort()
    merged = []

    for start, end in intervals:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)

    return merged


def build_report(segments, floor):
    suggestions = []
    suggestions.extend(find_filler_suggestions(segments))
    suggestions.extend(find_dead_air_suggestions(segments, floor))
    suggestions.extend(find_repeat_suggestions(segments))

    suggestions.sort(key=lambda item: (item["start"], item["kind"]))

    intervals = merge_intervals(suggestions)
    total_suggested = sum(end - start for start, end in intervals)

    last_end = max((item["end"] for item in segments), default=0)
    total_suggested = min(total_suggested, last_end)

    return {
        "segment_count": len(segments),
        "suggestion_count": len(suggestions),
        "estimated_review_seconds": round(total_suggested, 3),
        "suggestions": suggestions,
        "note": (
            "Suggestions are not automatic edits. Review the original "
            "video before removing anything."
        )
    }


def main():
    parser = argparse.ArgumentParser(
        description="Find possible dead air, filler cues, and repeated openings."
    )
    parser.add_argument("file", help="Path to .srt, .vtt, or .json transcript")
    parser.add_argument(
        "--floor",
        type=float,
        default=0.45,
        help="Minimum speech gap in seconds to flag (default: 0.45)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the report as JSON"
    )

    args = parser.parse_args()

    if args.floor < 0:
        parser.error("--floor cannot be negative")

    path = Path(args.file)

    if not path.is_file():
        parser.error(f"File not found: {path}")

    try:
        segments = load_segments(path)

        if not segments:
            raise ValueError("No valid transcript segments were found.")

        report = build_report(segments, args.floor)

    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"Transcript segments: {report['segment_count']}")
    print(f"Suggestions: {report['suggestion_count']}")
    print(
        "Estimated suggested time: "
        f"{report['estimated_review_seconds']:.2f} seconds"
    )
    print()

    for item in report["suggestions"]:
        print(
            f"[{item['kind']}] "
            f"{item['start']:.2f}s - {item['end']:.2f}s"
        )
        if item["text"]:
            print(f"  Text: {item['text']}")
        print(f"  Note: {item['reason']}")
        print()

    print(report["note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
