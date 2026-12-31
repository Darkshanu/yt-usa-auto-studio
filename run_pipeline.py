#!/usr/bin/env python3
"""One-command USA YouTube Automation Studio orchestrator."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from studio.media_gen import generate_visuals_and_thumbnail
from studio.scheduler import compute_next_usa_slots, load_history, pick_next_topic, save_history
from studio.script_gen import generate_video_package
from studio.video_editor import render_video
from studio.voice_gen import generate_voiceover_and_srt
from studio.youtube_uploader import upload_video_to_youtube

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
HISTORY_PATH = ROOT / "data" / "history.json"
OUTPUT_ROOT = ROOT / "output"


def load_config() -> dict[str, Any]:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "channel_name": "USA Daily Pulse",
        "default_niche": "finance",
        "default_format": "shorts",
        "voice": "en-US-AndrewNeural",
        "usa_timezone": "America/New_York",
        "usa_publish_times_local": ["11:00", "17:00", "20:00"],
        "youtube_category_id": "27",
        "privacy_status": "private",
        "auto_upload": False,
        "made_for_kids": False,
        "default_hashtags": ["#Shorts", "#USA"],
    }


def run_single(
    topic: str | None,
    niche: str | None,
    video_format: str | None,
    do_upload: bool,
    slot: dict[str, str] | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    config = cfg or load_config()
    history = load_history(HISTORY_PATH)

    chosen_niche = niche or config.get("default_niche", "finance")
    chosen_format = video_format or config.get("default_format", "shorts")
    chosen_topic = (topic or "").strip() or pick_next_topic(chosen_niche, history)

    pkg = generate_video_package(
        topic=chosen_topic,
        niche=chosen_niche,
        video_format=chosen_format,
        default_hashtags=config.get("default_hashtags"),
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = OUTPUT_ROOT / f"{stamp}-{pkg.slug}"
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "script.json").write_text(
        json.dumps(pkg.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "seo_pack.txt").write_text(
        f"TITLE:\n{pkg.title}\n\n"
        f"DESCRIPTION:\n{pkg.description}\n\n"
        f"TAGS:\n{', '.join(pkg.tags)}\n\n"
        f"PINNED COMMENT:\n{pkg.pinned_comment}\n\n"
        f"THUMBNAIL TEXT:\n{pkg.thumbnail_text}\n",
        encoding="utf-8",
    )

    voice_res = generate_voiceover_and_srt(
        full_narration=pkg.full_narration,
        scenes=pkg.scenes,
        out_dir=out_dir,
        voice=config.get("voice", "en-US-AndrewNeural"),
    )

    media_res = generate_visuals_and_thumbnail(
        scenes=pkg.scenes,
        niche=chosen_niche,
        video_format=chosen_format,
        thumbnail_text=pkg.thumbnail_text,
        out_dir=out_dir,
    )

    edit_res = render_video(
        frame_paths=media_res["frames"],
        scenes=pkg.scenes,
        audio_path=voice_res["audio_path"],
        srt_path=voice_res["srt_path"],
        out_dir=out_dir,
        video_format=chosen_format,
    )

    publish_slot = slot or compute_next_usa_slots(
        config.get("usa_publish_times_local", ["11:00", "17:00", "20:00"]),
        count=1,
        usa_tz_name=config.get("usa_timezone", "America/New_York"),
    )[0]

    upload_res = upload_video_to_youtube(
        video_path=edit_res.get("video_path", ""),
        title=pkg.title,
        description=pkg.description,
        tags=pkg.tags,
        category_id=str(config.get("youtube_category_id", "27")),
        privacy_status=str(config.get("privacy_status", "private")),
        publish_at_utc=publish_slot["publish_at_utc"],
        thumbnail_path=media_res.get("thumbnail_path", ""),
        made_for_kids=bool(config.get("made_for_kids", False)),
        credentials_dir=ROOT / "credentials",
        dry_run=not (do_upload or bool(config.get("auto_upload", False))),
    )

    summary: dict[str, Any] = {
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "topic": pkg.topic,
        "title": pkg.title,
        "niche": chosen_niche,
        "format": chosen_format,
        "output_dir": str(out_dir),
        "script_engine": pkg.script_engine,
        "voice_engine": voice_res["engine"],
        "visual_engine": media_res["engine"],
        "render_status": edit_res["status"],
        "video_path": edit_res.get("video_path", ""),
        "thumbnail_path": media_res.get("thumbnail_path", ""),
        "schedule": publish_slot,
        "upload": {"uploaded": upload_res["uploaded"], "mode": upload_res["mode"], "reason": upload_res.get("reason", "")},
    }

    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    history.append(summary)
    save_history(HISTORY_PATH, history)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="USA YouTube Automation Studio")
    parser.add_argument("--auto", action="store_true", help="Pick next unused USA high-RPM topic automatically")
    parser.add_argument("--topic", type=str, default="", help="Custom topic/title")
    parser.add_argument("--niche", choices=["finance", "tech_ai", "psychology", "history", "facts"], default=None)
    parser.add_argument("--format", choices=["shorts", "long"], default=None)
    parser.add_argument("--week", action="store_true", help="Batch-generate 7 daily USA videos")
    parser.add_argument("--upload", action="store_true", help="Upload to YouTube via official Data API v3 OAuth")
    parser.add_argument("--status", action="store_true", help="Show history and next USA publish slots")
    args = parser.parse_args()

    cfg = load_config()

    if args.status:
        history = load_history(HISTORY_PATH)
        slots = compute_next_usa_slots(
            cfg.get("usa_publish_times_local", ["11:00", "17:00", "20:00"]),
            count=3,
            usa_tz_name=cfg.get("usa_timezone", "America/New_York"),
        )
        print(json.dumps({"total_generated": len(history), "recent": history[-5:], "next_usa_slots": slots}, indent=2, ensure_ascii=False))
        return 0

    if args.week:
        slots = compute_next_usa_slots(
            cfg.get("usa_publish_times_local", ["11:00", "17:00", "20:00"]),
            count=7,
            usa_tz_name=cfg.get("usa_timezone", "America/New_York"),
        )
        results = [run_single(None, args.niche, args.format, args.upload, slot=s, cfg=cfg) for s in slots]
        print(json.dumps({"batch_count": len(results), "videos": results}, indent=2, ensure_ascii=False))
        return 0

    if args.auto or args.topic:
        res = run_single(args.topic or None, args.niche, args.format, args.upload, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
