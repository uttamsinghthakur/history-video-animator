"""Chapter / title card scene renderer with animated typography and rules."""

from __future__ import annotations

import textwrap
from PIL import Image, ImageDraw

from ..easing import ease_out_cubic, ease_out_quart, segment_progress
from ..models import SceneSpec
from ..textures import draw_ornamental_divider, make_parchment_background
from ..theme import Theme, load_font


def _centered_text(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font,
    color: tuple[int, int, int, int],
    max_chars: int = 34,
    line_spacing: float = 1.18,
) -> int:
    lines = textwrap.wrap(text, width=max_chars) if text else []
    cur_y = y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        lw = bbox[2] - bbox[0]
        lh = bbox[3] - bbox[1]
        draw.text((cx - lw // 2, cur_y), line, font=font, fill=color)
        cur_y += int(lh * line_spacing + 6)
    return cur_y


def render_chapter_frame(
    scene: SceneSpec,
    width: int,
    height: int,
    t: float,
    duration: float,
    theme: Theme,
) -> Image.Image:
    portrait = height > width
    img = make_parchment_background(width, height, theme, ornate=True).copy()
    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = width // 2, int(height * (0.43 if portrait else 0.45))

    p_badge = ease_out_cubic(segment_progress(t, 0.05, 0.7))
    p_title = ease_out_quart(segment_progress(t, 0.18, 1.05))
    p_rule = ease_out_cubic(segment_progress(t, 0.42, 1.25))
    p_sub = ease_out_cubic(segment_progress(t, 0.62, 1.4))

    # Date banner pill
    if scene.date_label:
        date_font = load_font(int(min(width, height) * 0.038), kind="sans", bold=True)
        bbox = draw.textbbox((0, 0), scene.date_label.upper(), font=date_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        px, py = tw + 36, th + 16
        y_off = int((1.0 - p_badge) * 18)
        by = int(cy - min(width, height) * (0.19 if portrait else 0.21)) + y_off
        draw.rounded_rectangle(
            [cx - px // 2, by, cx + px // 2, by + py],
            radius=6,
            fill=(*theme.accent, int(235 * p_badge)),
        )
        draw.text(
            (cx - tw // 2, by + 6),
            scene.date_label.upper(),
            font=date_font,
            fill=(248, 242, 228, int(255 * p_badge)),
        )

    # Main title
    title_size = int(width * (0.095 if portrait else 0.068))
    title_font = load_font(title_size, kind="serif", bold=True)
    y_title_off = int((1.0 - p_title) * 26)
    next_y = _centered_text(
        draw,
        cx,
        cy - int(title_size * 0.8) + y_title_off,
        scene.title,
        title_font,
        (*theme.ink, int(255 * p_title)),
        max_chars=18 if portrait else 28,
        line_spacing=1.12,
    )

    # Ornamental animated divider
    draw_ornamental_divider(
        draw,
        cx,
        next_y + 18,
        half_width=int(width * (0.28 if portrait else 0.20)),
        color=theme.gold,
        progress=p_rule,
    )

    # Subtitle
    if scene.subtitle:
        sub_font = load_font(int(min(width, height) * 0.042), kind="serif", bold=False)
        _centered_text(
            draw,
            cx,
            next_y + 42 + int((1.0 - p_sub) * 16),
            scene.subtitle,
            sub_font,
            (*theme.ink_muted, int(255 * p_sub)),
            max_chars=26 if portrait else 48,
            line_spacing=1.25,
        )

    # Kicker/chapter tag at bottom
    chapter_tag = scene.data.get("kicker", "")
    if chapter_tag:
        k_font = load_font(int(min(width, height) * 0.026), kind="sans", bold=True)
        kb = draw.textbbox((0, 0), chapter_tag.upper(), font=k_font)
        draw.text(
            (cx - (kb[2] - kb[0]) // 2, int(height * (0.12 if portrait else 0.11))),
            chapter_tag.upper(),
            font=k_font,
            fill=(*theme.gold, int(210 * p_badge)),
        )

    return img
