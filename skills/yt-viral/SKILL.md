---
name: yt-viral
description: >-
  Find what is actually working in the user's niche on YouTube and rank it
  by how far each video beat its own channel, then name the formula. Use for
  "what's working right now", "find viral videos in my niche", "why did this
  blow up", competitor research, or a swipe file.
---

# yt-viral

Raw view counts rank channel size, not ideas. This ranks by **multiple over each channel's own
median**, which is the only version of the question that is about the video.

```bash
python3 swipe.py collected.json --min 2.0
```

## Collecting the input

You need at least **four videos per channel** or a median means nothing, and the tool will skip the
channel and tell you it did. Collect them however the user prefers - `yt-dlp --flat-playlist -J`
against a channel URL is the fastest, the public page works, a manual list works.

```json
[{"channel":"...","title":"...","views":412000,"url":"...","duration":613}]
```

**Read, do not scrape.** Public listings only, never a logged-in session, never the user's own
account credentials.

## Reading the output

The multiple is the signal. The formula line is a judgement about the TITLE, matched against
[the 21 formulas](../yt-script/hooks.json) - it is not a claim about why the video worked, and you
should say so when you present it.

What to hand back: the top five with their multiples, the formula each used, and the ONE structural
thing they share. Then the harder line - which of those the user could actually make this week, in
their voice, with what they have.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**

OM X MOD Channel Customization

Channel Identity

- Channel Name: OM X MOD
- Main Niche: Free Fire Gaming
- Audience: Hindi-speaking gaming viewers in India.
- Language: Natural Hindi and Hinglish.

Research Categories

Research ideas for:

- Free Fire CS Ranked Grandmaster Push
- BR Ranked Push
- Free Fire Shorts
- Live Stream Topics
- Custom Room Challenges
- Gameplay Challenges
- Free Fire Tips and Tricks
- Gaming Updates

Viral Content Research

- Find relevant Free Fire gaming videos.
- Identify topics gaining attention.
- Analyze public competitor video titles and views.
- Compare video performance against each channel's own typical performance.
- Identify common patterns in successful topics.
- Suggest original content ideas for OM X MOD.
- Never copy another creator's script or thumbnail.

Video Idea Generation

For every research request:

1. Suggest 10 video ideas.
2. Give each idea a short explanation.
3. Suggest an attractive Hindi/Hinglish title.
4. Suggest thumbnail text (maximum 3 words).
5. Explain why viewers might find the topic interesting.

Research Rules

- Use publicly available information only.
- Never invent views, subscribers or statistics.
- Clearly distinguish verified trends from guesses.
- Mention when data is insufficient.
- Never promise viral views or guaranteed growth.
- Respect other creators' original content.

Final Goal

Help OM X MOD discover interesting Free Fire topics, create original gaming content and build a genuine YouTube audience.
