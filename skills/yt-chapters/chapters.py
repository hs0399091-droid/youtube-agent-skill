
#!/usr/bin/env python3
"""
chapters.py - Create YouTube chapters from Hindi,
Hinglish and English transcripts.

Usage:
python3 chapters.py transcript.srt
python3 chapters.py transcript.vtt --target 8
python3 chapters.py transcript.json --json
"""

import argparse
import json
import re
import sys
from pathlib import Path


STOP = set("""
the and for with that this from have your you are was were
will what when where which who how then than into about
there their they them has had his her she he its not but
can could should would bhi hai hain tha thi theek aur
ka ki ke ko se mein me mai par parantu ek yeh ye woh
kya kaise kab kahan kyun nahi nahin nahi hai ho raha
rahe rahi kar karna kiya karo apna apni apne hum main
aap tum mera meri mere is us in on to of or an as at
it be do if so no yes
""".split())


def timestamp(value):
    value = str(value).replace(",", ".").strip()
    parts = value.split(":")

    try:
        if len(parts) == 3:
            h, m, s = parts
            return int(h) * 3600 + int(m) * 60 + float(s)
        if len(parts) == 2:
            m, s = parts
            return int(m) * 60 + float(s)
    except ValueError:
        return None

    return None


def format_time(seconds):
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def load_srt(text):
    blocks = re.split(r"\n\s*\n", text.strip())
    cues = []

    for block in blocks:
        lines = block.strip().splitlines()
        time_line = next(
            (line for line in lines if "-->" in line), None
        )

        if not time_line:
            continue

        left, right = time_line.split("-->", 1)
        start = timestamp(left.strip())
        end = timestamp(right.strip().split()[0])

        if start is None or end is None or end <= start:
            continue

        index = lines.index(time_line)
        content = " ".join(lines[index + 1:]).strip()
        content = re.sub(r"<[^>]+>", "", content)

        if content:
            cues.append({
                "start": start,
                "end": end,
                "text": content
            })

    return cues


def load_json(text):
    data = json.loads(text)

    if isinstance(data, dict):
        segments = data.get("segments", [])
    elif isinstance(data, list):
        segments = data
    else:
        segments = []

    cues = []

    for item in segments:
        if not isinstance(item, dict):
            continue

        start = item.get("start")
        end = item.get("end")
        content = item.get("text", "")

        if start is None or end is None or not content:
            continue

        try:
            start = float(start)
            end = float(end)
        except (TypeError, ValueError):
            continue

        if end > start:
            cues.append({
                "start": start,
                "end": end,
                "text": str(content).strip()
            })

    return cues


def load_transcript(path):
    text = Path(path).read_text(encoding="utf-8-sig")

    if Path(path).suffix.lower() == ".json":
        return load_json(text)

    return load_srt(text)


def keywords(text):
    words = re.findall(
        r"[a-zA-Z0-9]+|[\u0900-\u097F]+",
        text.lower()
    )

    return {
        word for word in words
        if len(word) >= 2 and word not in STOP
    }


def make_title(text):
    words = keywords(text)

    if not words:
        return "New Topic"

    selected = sorted(words, key=lambda w: (-len(w), w))[:3]

    return " ".join(selected).title()


def find_chapters(cues, target=8):
    if len(cues) < 3:
        return []

    duration = max(c["end"] for c in cues)

    if duration < 30:
        return []

    candidates = []

    for i in range(1, len(cues)):
        previous = cues[i - 1]
        current = cues[i]

        gap = current["start"] - previous["end"]

        before = " ".join(
            c["text"] for c in cues[max(0, i - 5):i]
        )

        after = " ".join(
            c["text"] for c in cues[i:min(len(cues), i + 5)]
        )

        old_words = keywords(before)
        new_words = keywords(after)

        if not old_words or not new_words:
            shift = 0
        else:
            union = old_words | new_words
            shift = 1 - len(old_words & new_words) / len(union)

        score = shift * 3 + min(max(gap, 0), 8) * 0.2

        candidates.append({
            "time": current["start"],
            "score": score,
            "title": make_title(after)
        })

    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    picked = [{"time": 0, "title": make_title(
        " ".join(c["text"] for c in cues[:5])
    )}]

    for item in candidates:
        if len(picked) >= target:
            break

        time = item["time"]

        if time < 10 or duration - time < 10:
            continue

        if all(abs(time - p["time"]) >= 10 for p in picked):
            picked.append(item)

    picked.sort(key=lambda item: item["time"])

    chapters = []

    for item in picked:
        chapters.append({
            "start": round(item["time"], 2),
            "label": item["title"]
        })

    return chapters


def main():
    parser = argparse.ArgumentParser(
        description="Create YouTube chapters from transcripts."
    )

    parser.add_argument("file", help="SRT, VTT or JSON transcript")
    parser.add_argument(
        "--target", type=int, default=8,
        help="Maximum number of chapters"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Print JSON output"
    )

    args = parser.parse_args()

    if args.target < 3:
        parser.error("--target must be at least 3")

    try:
        cues = load_transcript(args.file)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error reading transcript: {error}")
        sys.exit(1)

    cues.sort(key=lambda c: c["start"])

    if len(cues) < 3:
        print("Not enough transcript entries.")
        sys.exit(1)

    chapters = find_chapters(cues, args.target)

    valid = (
        len(chapters) >= 3
        and chapters[0]["start"] == 0
        and all(
            chapters[i]["start"] - chapters[i - 1]["start"] >= 10
            for i in range(1, len(chapters))
        )
        and all(
            max(c["end"] for c in cues) - c["start"] >= 10
            for c in chapters
        )
    )

    if args.json:
        print(json.dumps({
            "valid": valid,
            "chapters": [
                {
                    "timestamp": format_time(c["start"]),
                    "title": c["label"]
                }
                for c in chapters
            ]
        }, ensure_ascii=False, indent=2))
        return

    if not valid:
        print("Could not create 3 valid chapters.")
        print("Use a longer transcript with more topic changes.")
        sys.exit(1)

    print("\nYouTube Chapters\n")

    for chapter in chapters:
        print(
            f"{format_time(chapter['start'])} "
            f"{chapter['label']}"
        )

    print("\nCheck chapter titles before publishing.")


if __name__ == "__main__":
    main()
