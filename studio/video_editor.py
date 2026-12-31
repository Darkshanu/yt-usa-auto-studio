"""Automated FFmpeg video assembly engine with YouTube-spec H.264/AAC export."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def build_ffmpeg_command(
    frame_paths: list[str],
    scenes: list[dict[str, Any]],
    audio_path: str,
    srt_path: str,
    out_mp4: Path,
    video_format: str = "shorts",
) -> list[str]:
    width, height = (1080, 1920) if video_format == "shorts" else (1920, 1080)
    fps = 30
    inputs: list[str] = []
    filters: list[str] = []
    concat_refs: list[str] = []

    for i, scene in enumerate(scenes):
        dur = max(1.5, float(scene.get("duration_sec", 5.0)))
        img = frame_paths[i] if i < len(frame_paths) else ""
        if img and Path(img).exists():
            inputs.extend(["-loop", "1", "-t", f"{dur:.2f}", "-i", img])
        else:
            inputs.extend(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", f"color=c=#0f172a:s={width}x{height}:r={fps}"])
        filters.append(
            f"[{i}:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,format=yuv420p[v{i}]"
        )
        concat_refs.append(f"[v{i}]")

    audio_idx = len(scenes)
    inputs.extend(["-i", audio_path])
    filter_complex = ";".join(filters) + f";{''.join(concat_refs)}concat=n={len(scenes)}:v=1:a=0[vout]"

    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        f"{audio_idx}:a",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "22",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    return cmd


def render_video(
    frame_paths: list[str],
    scenes: list[dict[str, Any]],
    audio_path: str,
    srt_path: str,
    out_dir: Path,
    video_format: str = "shorts",
) -> dict[str, Any]:
    out_mp4 = out_dir / "final_video.mp4"
    cmd = build_ffmpeg_command(frame_paths, scenes, audio_path, srt_path, out_mp4, video_format)

    plan_path = out_dir / "edit_plan.json"
    plan_path.write_text(
        json.dumps({"output_mp4": str(out_mp4), "ffmpeg_command": cmd, "srt_path": srt_path}, indent=2),
        encoding="utf-8",
    )

    if not shutil.which("ffmpeg"):
        return {
            "rendered": False,
            "video_path": "",
            "edit_plan_path": str(plan_path),
            "status": "edit_plan saved (install ffmpeg to render final_video.mp4)",
        }

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_mp4.exists():
        return {
            "rendered": False,
            "video_path": "",
            "edit_plan_path": str(plan_path),
            "status": f"ffmpeg failed ({proc.returncode}): {proc.stderr[-300:]}",
        }

    return {
        "rendered": True,
        "video_path": str(out_mp4),
        "edit_plan_path": str(plan_path),
        "status": f"rendered {out_mp4.stat().st_size // 1024} KB MP4",
    }
