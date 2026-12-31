"""Smart USA peak-time scheduler (EST/EDT -> UTC & IST) and non-repeating topic queue."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from studio.script_gen import TOPIC_BANK


def compute_next_usa_slots(
    publish_times_local: list[str],
    count: int = 1,
    usa_tz_name: str = "America/New_York",
    now_utc: datetime | None = None,
) -> list[dict[str, str]]:
    now = now_utc or datetime.now(timezone.utc)
    try:
        usa_tz = ZoneInfo(usa_tz_name)
    except Exception:
        usa_tz = timezone(timedelta(hours=-5))
    try:
        ist_tz = ZoneInfo("Asia/Kolkata")
    except Exception:
        ist_tz = timezone(timedelta(hours=5, minutes=30))

    now_local = now.astimezone(usa_tz)
    slots: list[dict[str, str]] = []
    day_offset = 0

    while len(slots) < count and day_offset < 60:
        day = now_local.date() + timedelta(days=day_offset)
        for hm in sorted(publish_times_local):
            hh, mm = (int(x) for x in hm.split(":"))
            candidate_local = datetime(day.year, day.month, day.day, hh, mm, tzinfo=usa_tz)
            if candidate_local <= now_local + timedelta(minutes=15):
                continue
            cand_utc = candidate_local.astimezone(timezone.utc)
            cand_ist = candidate_local.astimezone(ist_tz)
            slots.append(
                {
                    "usa_local": candidate_local.strftime("%Y-%m-%d %I:%M %p %Z"),
                    "ist_local": cand_ist.strftime("%Y-%m-%d %I:%M %p IST"),
                    "publish_at_utc": cand_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            )
            if len(slots) >= count:
                break
        day_offset += 1

    return slots


def load_history(history_path: Path) -> list[dict[str, Any]]:
    if not history_path.exists():
        return []
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(history_path: Path, entries: list[dict[str, Any]]) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")


def pick_next_topic(niche: str, history: list[dict[str, Any]]) -> str:
    used = {str(h.get("topic", "")).strip().lower() for h in history}
    bank = TOPIC_BANK.get(niche) or TOPIC_BANK["finance"]
    for topic in bank:
        if topic.lower() not in used:
            return topic
    # Fallback across all niches before recycling
    for other_bank in TOPIC_BANK.values():
        for topic in other_bank:
            if topic.lower() not in used:
                return topic
    return bank[len(history) % len(bank)]
