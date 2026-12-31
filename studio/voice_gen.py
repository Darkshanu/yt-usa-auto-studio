"""Free US English voiceover (Edge-TTS) & synchronized SRT subtitle generator."""

from __future__ import annotations

import asyncio
import math
import struct
import wave
from pathlib import Path
from typing import Any


def _format_srt_time(seconds: float) -> str:
    ms = int(round((seconds % 1.0) * 1000))
    total = int(seconds)
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if ms >= 1000:
        ms -= 1000
        secs += 1
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt_from_scenes(scenes: list[dict[str, Any]], srt_path: Path) -> Path:
    cursor = 0.0
    blocks: list[str] = []
    for idx, scene in enumerate(scenes, start=1):
        dur = max(1.5, float(scene.get("duration_sec", 5.0)))
        start_ts = _format_srt_time(cursor)
        end_ts = _format_srt_time(cursor + dur)
        text = str(scene.get("narration") or scene.get("caption") or "").strip()
        blocks.append(f"{idx}\n{start_ts} --> {end_ts}\n{text}\n")
        cursor += dur
    srt_path.write_text("\n".join(blocks), encoding="utf-8")
    return srt_path


def _write_placeholder_wav(wav_path: Path, duration_sec: float, sample_rate: int = 16000) -> Path:
    frames = max(1, int(math.ceil(duration_sec * sample_rate)))
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<h", 0) * frames)
    return wav_path


async def _run_edge_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts  # type: ignore

    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(out_mp3))


def generate_voiceover_and_srt(
    full_narration: str,
    scenes: list[dict[str, Any]],
    out_dir: Path,
    voice: str = "en-US-AndrewNeural",
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    srt_path = write_srt_from_scenes(scenes, out_dir / "captions.srt")
    total_dur = sum(max(1.5, float(s.get("duration_sec", 5.0))) for s in scenes)

    mp3_path = out_dir / "voiceover.mp3"
    try:
        asyncio.run(_run_edge_tts(full_narration, voice, mp3_path))
        return {
            "audio_path": str(mp3_path),
            "srt_path": str(srt_path),
            "voice": voice,
            "engine": "edge-tts",
            "duration_sec": round(total_dur, 2),
        }
    except Exception:
        wav_path = _write_placeholder_wav(out_dir / "voiceover.wav", min(total_dur, 60.0))
        return {
            "audio_path": str(wav_path),
            "srt_path": str(srt_path),
            "voice": voice,
            "engine": "silent-placeholder (install edge-tts for live US voice)",
            "duration_sec": round(total_dur, 2),
        }
