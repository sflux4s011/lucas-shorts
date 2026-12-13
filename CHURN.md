# Daily short-form churn: discipline & motivation (faceless)

Channel: Instagram theblueprint0118, TikTok lux4sss.1, YouTube (Metricool brand blogId 8820647, timezone America/New_York).
Niche: discipline, motivation, rich-life mindset. Voice: Kokoro `af_heart` (female). Audience: young guys building themselves.

## Setup (fresh session)
```
pip install -q --break-system-packages cairocffi kokoro-onnx soundfile opencv-python-headless numpy
python3 tools/make_short.py specs/EXAMPLE.json /tmp/x.mp4   # first run downloads the voice model from GitHub
```

## Making a video
1. Pick a topic NOT already in `topics_used.txt`. Rotate the three angles: discipline / motivation / rich-life habits.
2. Write `specs/YYYY-MM-DD-a.json` (see `specs/EXAMPLE.json` and the docstring in `tools/make_short.py`).
3. Render: `python3 tools/make_short.py specs/<file>.json videos/<same-name>.mp4 af_heart`
4. Check 3 stills with ffmpeg (start, middle, end): captions readable, no stray `*`, nothing overlapping.
5. Append the topic to `topics_used.txt`, commit, push to main.
6. Public media URL: `https://raw.githubusercontent.com/sflux4s011/lucas-shorts/main/videos/<file>.mp4`

## Retention rules (these drive views)
- 7 to 9 shots, 17 to 25 seconds total. First shot `"hook": true` so the caption is on screen from frame 1.
- Hook = bold claim, number, or "while they..." contrast. No slow intros.
- Every shot uses a DIFFERENT style; vary palettes. Captions max ~22 characters per line, 2 lines, one *accent* word.
- Spoken `line` matches the caption closely (natural phrasing, numbers written as words).
- End with a question that invites comments ("Which one are you?", "What's your 1% today?").
- Original scripts only. Never reuse other creators' footage, audio, or quotes from real people.

## Posting (Metricool `createScheduledPost`)
- providers: instagram (REEL, showReelOnFeed true), youtube (type short, public, madeForKids false, title ends with #shorts), tiktok (PUBLIC_TO_EVERYONE).
- Caption: 1–2 punchy lines + question + 👇, then 5 hashtags.
- Slots: 09:00, 12:00 and 19:00 America/New_York (3 a day).
- WEEKLY BATCH APPROVAL: create every post with draft: true first (nothing publishes). Message Lucas the full list (day, time, title) with a few videos attached.
  Only after Lucas replies "yes" in chat for THAT batch, update each draft with updateScheduledPost to draft: false, autoPublish: true.
  Never publish or auto-publish a batch he has not approved in chat. If he asks to drop or change some videos, do that first.

## Daily analytics study (do this BEFORE writing new scripts)
Pull the last 14 days with Metricool `getAnalyticsDataByMetrics` (brandId 8820647):
- YouTube Shorts: YTVP02 date/time, YTVP17 title, YTVP06 views, YTVP08 avg view duration, YTVP09 likes, YTVP11 comments, YTVP12 shares
- TikTok: TKPO02 date/time, TKPO05 description, TKPO07 views, TKPO15 avg time watched, TKPO13 full-watch rate, TKPO16 For You %, TKPO08 likes, TKPO09 comments, TKPO10 shares
- Instagram Reels: IGRE02 date/time, IGRE03 caption, IGRE23 views, IGRE27 retention, IGRE30 skip rate, IGRE24 avg watch time, IGRE12 saves, IGRE21 shares, IGRE07 comments
Match each result to its spec via `posts.csv` (date, slot, spec file, title, hook, topic, styles).
Judge videos by (in order): retention / avg % watched, 3-second skip rate (hook strength), views, shares + saves, comments.
Append a dated entry to `performance.md`: top and bottom video, what differed (hook type, topic angle, styles, length, palette), and 1–3 concrete changes for the next scripts.
Then APPLY those changes: reuse winning hook patterns, topics and styles; drop losing ones. Never copy a winner word for word; make a new variation.
Once a week (Sundays) also write a short weekly summary at the top of `performance.md`.
After scheduling, append both new posts to `posts.csv`.
