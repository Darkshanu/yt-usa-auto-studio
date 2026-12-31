---
name: yt-usa-auto-studio
description: One-command USA YouTube automation pipeline. Generates high-retention US English scripts, SEO packs, Edge-TTS voiceovers, SRT captions, thumbnails, edited MP4 videos, and EST->IST/UTC schedules.
---

# USA YouTube Automation Studio Skill

When the user asks to create today's USA YouTube video (or a 7-day batch), run:

```bash
# Single auto video (next unused high-RPM USA topic)
python3 run_pipeline.py --auto

# Custom topic + niche + format
python3 run_pipeline.py --topic "<TOPIC>" --niche finance --format shorts

# Full 7-day batch
python3 run_pipeline.py --week

# Check queue & next USA peak publish slots (EST + IST + UTC)
python3 run_pipeline.py --status

# Upload via official YouTube Data API v3 (only after credentials/client_secrets.json is set)
python3 run_pipeline.py --auto --upload
```

Safety rules:
- Keep `auto_upload: false` until the user configures `credentials/client_secrets.json`.
- Never commit `.env`, `credentials/`, `token.json`, or `output/`.
