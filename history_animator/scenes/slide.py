"""Illustrated slide scene with Ken Burns pan/zoom, parallax vignette, and caption card."""

from __future__ import annotations

import textwrap
from pathlib import Path
from PIL import Image, ImageDraw

from ..assets import generate_artwork
from ..easing import ease_in_out_cubic, ease_out_cubic, lerp, segment_progress
from ..models import SceneSpec
from ..theme import Theme, load_font


def _load_or_generate_art(scene: SceneSpec, width: int, height: int, theme: Theme) -> Image.Image:
    overscan_w, overscan_h = int(width * 1.24), int(height * 1.24)
    img_path = scene.data.get("image")
    if img_path:
        p = Path(img_path)
        if p.exists():
            src = Image.open(p).convert("RGB")
            # Cover crop preserving aspect ratio
            src_ratio = src.width / max(1, src.height)
            dst_ratio = overscan_w / max(1, overscan_h)
            if src_ratio > dst_ratio:
                nh = overscan_h
                nw = int(nh * src_ratio)
            else:
                nw = overscan_w
                nh = int(nw / src_ratio)
            resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
            left = (nw - overscan_w) // 2
            top = (nh - overscan_h) // 2
            return resized.crop((left, top, left + overscan_w, top + overscan_h))
    art_kind = str(scene.data.get("art", "colosseum"))
    return generate_artwork(art_kind, overscan_w, overscan_h, theme)


def render_slide_frame(
    scene: SceneSpec,
    width: int,
    height: int,
    t: float,
    duration: float,
    theme: Theme,
) -> Image.Image:
    portrait = height > width
    base = _load_or_generate_art(scene, width, height, theme)
    progress = ease_in_out_cubic(segment_progress(t, 0.0, duration))

    # Ken Burns zoom & pan
    zoom_start = float(scene.data.get("zoom_start", 1.0))
    zoom_end = float(scene.data.get("zoom_end", 1.14))
    zoom = lerp(zoom_start, zoom_end, progress)
    pan_x = lerp(float(scene.data.get("pan_x_start", -0.04)), float(scene.data.get("pan_x_end", 0.04)), progress)
    pan_y = lerp(float(scene.data.get("pan_y_start", -0.02)), float(scene.data.get("pan_y_end", 0.02)), progress)

    crop_w = min(base.width, int(base.width / (zoom * 1.02)))
    crop_h = min(base.height, int(crop_w * (height / max(1, width))))
    if crop_h > base.height:
        crop_h = base.height
        crop_w = int(crop_h * (width / max(1, height)))

    cx = base.width / 2.0 + pan_x * (base.width - crop_w) * 1.6
    cy = base.height / 2.0 + pan_y * (base.height - crop_h) * 1.6
    x0 = max(0, min(base.width - crop_w, int(cx - crop_w / 2)))
    y0 = max(0, min(base.height - crop_h, int(cy - crop_h / 2)))
    img = base.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((width, height), Image.Resampling.BILINEAR)

    draw = ImageDraw.Draw(img, "RGBA")
    # Archival dark gradient bottom scrim for crisp typography
    for i in range(int(height * 0.42)):
        frac = i / max(1, height * 0.42)
        y = height - 1 - i
        alpha = int(175 * ((1.0 - frac) ** 1.4))
        draw.line([(0, y), (width, y)], fill=(18, 14, 10, alpha))

    # Subtle gold archival border
    pad = 18
    draw.rectangle([pad, pad, width - pad, height - pad], outline=(*theme.gold, 175), width=2)

    # Floating title / date plaque (upper left or upper center on portrait)
    hp = ease_out_cubic(segment_progress(t, 0.1, 0.85))
    title_font = load_font(int(min(width, height) * (0.056 if portrait else 0.058)), kind="serif", bold=True)
    date_font = load_font(int(min(width, height) * 0.028), kind="sans", bold=True)
    body_font = load_font(int(min(width, height) * 0.030), kind="serif", bold=False)

    px = int(width * 0.06)
    py = int(height * (0.09 if portrait else 0.08)) + int((1.0 - hp) * 18)
    if scene.date_label:
        db = draw.textbbox((0, 0), scene.date_label.upper(), font=date_font)
        draw.rounded_rectangle(
            [px, py, px + (db[2] - db[0]) + 28, py + (db[3] - db[1]) + 14],
            radius=5,
            fill=(*theme.accent, int(235 * hp)),
        )
        draw.text((px + 14, py + 5), scene.date_label.upper(), font=date_font, fill=(250, 244, 232, int(255 * hp)))
        py += (db[3] - db[1]) + 26

    if scene.title:
        for ln in textwrap.wrap(scene.title, width=22 if portrait else 34):
            draw.text((px + 2, py + 2), ln, font=title_font, fill=(0, 0, 0, int(165 * hp)))
            draw.text((px, py), ln, font=title_font, fill=(248, 241, 224, int(255 * hp)))
            py += int(title_font.size * 1.15)

    # Optional bullets card on the side/bottom
    bullets = scene.data.get("bullets", [])
    if bullets:
        bp = ease_out_cubic(segment_progress(t, 0.55, 1.45))
        card_w = int(width * (0.86 if portrait else 0.44))
        card_x = (width - card_w) // 2 if portrait else px
        card_h = len(bullets) * int(body_font.size * 1.65) + 30
        card_y = int(height * (0.52 if portrait else 0.44)) + int((1.0 - bp) * 20)
        draw.rounded_rectangle(
            [card_x, card_y, card_x + card_w, card_y + card_h],
            radius=10,
            fill=(*theme.surface, int(228 * bp)),
            outline=(*theme.gold, int(185 * bp)),
            width=2,
        )
        by = card_y + 16
        for b in bullets:
            draw.ellipse([card_x + 18, by + 9, card_x + 26, by + 17], fill=(*theme.accent, int(245 * bp)))
            draw.text((card_x + 36, by), str(b), font=body_font, fill=(*theme.ink, int(255 * bp)))
            by += int(body_font.size * 1.65)

    return img
