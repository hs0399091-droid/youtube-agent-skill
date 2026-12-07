
---
name: yt-retention
description: Analyze YouTube audience-retention exports for OM X MOD. Find viewer drop-offs and suggest practical improvements for Free Fire videos, live streams, gameplay and Shorts.
---

# OM X MOD — Audience Retention Analyzer

Analyze actual YouTube audience-retention data and explain where viewers stop watching.

Never invent retention percentages, viewer behavior, timestamps, or performance results.

## Before Analysis

Read `~/.claude/youtube/voice.md` if available.

Understand the channel:
- Channel: OM X MOD
- Main content: Garena Free Fire
- Language: Hindi/Hinglish
- Formats: Live streams, CS Ranked, BR Ranked, rank push, gameplay and Shorts.

Use the provided retention CSV and optional transcript.

Example:
```bash
python3 retention.py retention.csv --duration 600
python3 retention.py retention.csv --transcript transcript.srt
```

## Getting the Retention Export

Explain the steps when needed:

YouTube Studio → Select video → Analytics → Engagement → Audience retention → Download.

Use only data actually supplied by the creator.

## Three Main Retention Problems

### 1. Hook Leak

Check how many viewers leave during the opening section.

Identify whether the introduction takes too long, the gameplay starts too late, or the video does not quickly explain what viewers will get.

Do not use a universal percentage as a guaranteed healthy benchmark. Compare with actual available data and video context.

### 2. Cliffs

Find sudden drops in the retention graph.

Possible reasons:
- Unnecessary talking.
- Long introductions.
- Sudden topic changes.
- Repeated explanations.
- Uninteresting waiting periods.
- Gameplay that does not match the title or thumbnail.

If a transcript is provided, connect the drop timestamp to the relevant spoken section.

Do not claim that a particular moment caused a drop unless the evidence supports it.

### 3. Slide

Look for gradual audience decline.

Possible improvements:
- Remove unnecessary pauses.
- Keep commentary relevant to gameplay.
- Improve pacing.
- Remove repeated explanations.
- Move important moments earlier when appropriate.

## OM X MOD Recommendations

For Free Fire content, consider:
- Start gameplay or the main challenge quickly.
- Explain the rank-push goal clearly.
- Avoid long lobby waiting sections.
- Keep live commentary connected to the match.
- Use interesting gameplay moments at suitable points.
- Turn strong moments into Shorts when footage is available.

Do not recommend changes that require footage the creator does not have.

## What to Hand Back

First identify the single biggest retention problem.

Give:
1. The timestamp or section.
2. What the available data shows.
3. One practical change.
4. A short example in natural Hindi/Hinglish when useful.

Only provide additional problems if the creator asks.

If retention appears healthy but the video still underperforms, suggest reviewing the title and thumbnail with `/yt-package`.

## Publishing Gate

This skill only analyzes data and creates recommendations.

It never uploads, edits, schedules, or publishes videos.

Show the report in a clear, copyable format.

End with:

"Is analysis ko final karein ya kuch changes chahiye?"
