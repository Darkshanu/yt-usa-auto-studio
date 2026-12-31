"""Visual slide & high-CTR YouTube thumbnail generator (Pillow + optional Pexels API)."""

from __future__ import annotations

import json
import os
import textwrap
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

NICHE_PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "finance": ((10, 25, 47), (22, 101, 52), (250, 204, 21)),
    "tech_ai": ((15, 23, 42), (30, 64, 175), (34, 211, 238)),
    "psychology": ((24, 16, 48), (109, 40, 217), (244, 114, 182)),
    "history": ((38, 24, 18), (146, 64, 14), (251, 191, 36)),
    "facts": ((17, 24, 39), (185, 28, 28), (253, 224, 71)),
}


def fetch_pexels_photo(query: str, dest: Path, orientation: str = "portrait") -> Path | None:
    api_key = os.getenv("PEXELS_API_KEY", "").strip()
    if not api_key:
        return None
    qs = urllib.parse.urlencode({"query": query, "per_page": 1, "orientation": orientation})
    req = urllib.request.Request(
        f"https://api.pexels.com/v1/search?{qs}",
        headers={"Authorization": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        photos = data.get("photos") or []
        if not photos:
            return None
        img_url = photos[0]["src"]["large2x"]
        urllib.request.urlretrieve(img_url, str(dest))
        return dest
    except Exception:
        return None


def _draw_gradient_pillow(
    width: int,
    height: int,
    top_rgb: tuple[int, int, int],
    bot_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    badge: str,
    headline: str,
    out_path: Path,
) -> Path:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    img = Image.new("RGB", (width, height), top_rgb)
    draw = ImageDraw.Draw(img)

    # Vertical gradient
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Accent bar
    bar_h = max(14, height // 55)
    draw.rectangle([0, height - bar_h, width, height], fill=accent_rgb)

    # Load font cleanly with default fallback
    font_size = max(36, int(min(width, height) * 0.085))
    small_size = max(20, int(font_size * 0.48))
    font = None
    small_font = None
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
    ):
        if Path(candidate).exists():
            font = ImageFont.truetype(candidate, font_size)
            small_font = ImageFont.truetype(candidate, small_size)
            break
    if font is None:
        font = ImageFont.load_default()
        small_font = font

    # Top badge pill
    margin = int(width * 0.08)
    draw.rounded_rectangle(
        [margin, int(height * 0.14), margin + int(width * 0.42), int(height * 0.21)],
        radius=18,
        fill=accent_rgb,
    )
    draw.text((margin + 20, int(height * 0.155)), badge[:20].upper(), fill=(15, 23, 42), font=small_font)

    # Wrapped bold headline
    wrapped = textwrap.wrap(headline, width=18 if width < height else 22)[:5]
    y_cursor = int(height * 0.34)
    line_step = int(font_size * 1.25)
    for line in wrapped:
        draw.text((margin + 4, y_cursor + 4), line, fill=(0, 0, 0), font=font)
        draw.text((margin, y_cursor), line, fill=(255, 255, 255), font=font)
        y_cursor += line_step

    img.save(str(out_path), quality=92)
    return out_path


def generate_visuals_and_thumbnail(
    scenes: list[dict[str, Any]],
    niche: str,
    video_format: str,
    thumbnail_text: str,
    out_dir: Path,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    top_rgb, bot_rgb, accent_rgb = NICHE_PALETTES.get(niche, NICHE_PALETTES["finance"])
    width, height = (1080, 1920) if video_format == "shorts" else (1920, 1080)
    orientation = "portrait" if video_format == "shorts" else "landscape"

    frame_paths: list[str] = []
    thumb_path = out_dir / "thumbnail.jpg"
    engine = "pillow-gradient"

    for scene in scenes:
        idx = int(scene["index"])
        out_img = out_dir / f"scene_{idx:02d}.jpg"
        fetched = fetch_pexels_photo(str(scene.get("visual_query", niche)), out_img, orientation)
        if fetched:
            frame_paths.append(str(fetched))
            continue
        try:
            _draw_gradient_pillow(
                width,
                height,
                top_rgb,
                bot_rgb,
                accent_rgb,
                str(scene.get("label", f"SCENE {idx}")),
                str(scene.get("caption", thumbnail_text)),
                out_img,
            )
            frame_paths.append(str(out_img))
        except ImportError:
            engine = "ffmpeg-color-fallback (install Pillow for rich slides & thumbnails)"
            frame_paths.append("")

    # Always try generating a crisp 1280x720 YouTube thumbnail
    saved_thumb = ""
    try:
        _draw_gradient_pillow(
            1280,
            720,
            top_rgb,
            bot_rgb,
            accent_rgb,
            "USA DAILY",
            thumbnail_text,
            thumb_path,
        )
        saved_thumb = str(thumb_path)
    except ImportError:
        saved_thumb = ""

    return {
        "frames": frame_paths,
        "thumbnail_path": saved_thumb,
        "resolution": f"{width}x{height}",
        "engine": engine,
    }
