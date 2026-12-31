# 🇺🇸 USA YT Auto Studio (Antigravity + Python + Android APK)

[![CI](https://github.com/Darkshanu/yt-usa-auto-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Darkshanu/yt-usa-auto-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**One-command YouTube Automation Studio** designed for **USA-based English channels** (`Shorts 9:16` & `Long-Form 16:9`) — with **Antigravity Skill (`SKILL.md`)**, **free Edge-TTS US voices**, **SRT captions**, **Pillow thumbnails + optional Pexels stock visuals**, **FFmpeg editor**, **EST → UTC/IST peak scheduler**, **official YouTube Data API v3 uploader**, and an **offline-ready Android APK control panel**!

---

## 📱 Download Android APK
Download the latest signed APK from [**GitHub Releases**](https://github.com/Darkshanu/yt-usa-auto-studio/releases/latest):
- Works **100% standalone on your phone** (offline USA topic generator, scripts, SEO pack, `.SRT` captions, EST→IST peak times & queue)
- Optionally connect to `python3 mobile_dashboard.py` on your PC/server to trigger full MP4 rendering & scheduled uploads straight from your phone!

---

## ⚡ Quick Start (1 Command!)

```bash
pip install -r requirements.txt

# 1. Auto-generate today's USA high-RPM video (script + SEO + voice + SRT + thumbnail + MP4 plan)
python3 run_pipeline.py --auto

# 2. Custom topic / niche / format
python3 run_pipeline.py --topic "3 Credit Card Traps in the USA" --niche finance --format shorts

# 3. Generate a full 7-day daily USA batch
python3 run_pipeline.py --week

# 4. Launch phone dashboard server (LAN)
python3 mobile_dashboard.py

# 5. Check history & next USA peak publish times
python3 run_pipeline.py --status
```

### Antigravity 1-Line Usage
This repo ships with [`SKILL.md`](SKILL.md) and [`AGENTS.md`](AGENTS.md). Just tell Antigravity:
> *"Run today's USA YouTube video using `yt-usa-auto-studio`"*

### Optional Upgrades (`.env`)
- `GROQ_API_KEY` — Upgrades scripts from built-in templates to Llama 3.3 70B
- `PEXELS_API_KEY` — Fetches real portrait/landscape stock photography per scene
- `credentials/client_secrets.json` — Official Google Cloud OAuth Desktop credentials to enable `--upload` (YouTube Data API v3)

---

## 🧪 Tests
```bash
python3 -m unittest discover -s tests -v
```

## 📄 License
MIT License — © 2026 [Darkshanu](https://github.com/Darkshanu).
