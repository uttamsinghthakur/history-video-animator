"""Dynamic timeline scene renderer with animated axis, markers, and stat counter."""

from __future__ import annotations

import textwrap
from PIL import Image, ImageDraw

from ..easing import ease_in_out_cubic, ease_out_back, ease_out_cubic, segment_progress
from ..models import SceneSpec
from ..textures import make_parchment_background
from ..theme import Theme, load_font


def render_timeline_frame(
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

    events = scene.data.get("events", [])
    if not events:
        events = [
            {"year": "509 BCE", "label": "Republic Founded"},
            {"year": "264 BCE", "label": "First Punic War"},
            {"year": "146 BCE", "label": "Carthage Falls"},
        ]

    # Header
    p_head = ease_out_cubic(segment_progress(t, 0.05, 0.6))
    h_font = load_font(int(min(width, height) * (0.058 if portrait else 0.062)), kind="serif", bold=True)
    sub_font = load_font(int(min(width, height) * 0.030), kind="sans", bold=True)
    if scene.date_label:
        db = draw.textbbox((0, 0), scene.date_label.upper(), font=sub_font)
        draw.text(
            ((width - (db[2] - db[0])) // 2, int(height * 0.075)),
            scene.date_label.upper(),
            font=sub_font,
            fill=(*theme.accent, int(235 * p_head)),
        )
    tb = draw.textbbox((0, 0), scene.title, font=h_font)
    draw.text(
        ((width - (tb[2] - tb[0])) // 2, int(height * 0.115)),
        scene.title,
        font=h_font,
        fill=(*theme.ink, int(255 * p_head)),
    )

    # Optional animated counter badge
    counter = scene.data.get("counter")
    if isinstance(counter, dict):
        c_start = float(counter.get("from", 0))
        c_end = float(counter.get("to", 100))
        suffix = str(counter.get("suffix", ""))
        label = str(counter.get("label", ""))
        cp = ease_in_out_cubic(segment_progress(t, 0.45, max(1.8, duration * 0.72)))
        val = int(round(c_start + (c_end - c_start) * cp))
        val_str = f"{val:,}{suffix}"
        c_font = load_font(int(min(width, height) * 0.068), kind="serif", bold=True)
        l_font = load_font(int(min(width, height) * 0.025), kind="sans", bold=True)
        vb = draw.textbbox((0, 0), val_str, font=c_font)
        lb = draw.textbbox((0, 0), label.upper(), font=l_font)
        box_w = max(vb[2] - vb[0], lb[2] - lb[0]) + 54
        box_h = (vb[3] - vb[1]) + (lb[3] - lb[1]) + 32
        bx0 = (width - box_w) // 2
        by0 = int(height * (0.205 if portrait else 0.215))
        draw.rounded_rectangle(
            [bx0, by0, bx0 + box_w, by0 + box_h],
            radius=10,
            fill=(*theme.surface, 235),
            outline=(*theme.gold, 210),
            width=2,
        )
        draw.text((bx0 + (box_w - (vb[2] - vb[0])) // 2, by0 + 8), val_str, font=c_font, fill=(*theme.accent, 255))
        if label:
            draw.text(
                (bx0 + (box_w - (lb[2] - lb[0])) // 2, by0 + box_h - (lb[3] - lb[1]) - 12),
                label.upper(),
                font=l_font,
                fill=(*theme.ink_muted, 240),
            )

    axis_prog = ease_in_out_cubic(segment_progress(t, 0.2, max(1.6, duration * 0.68)))
    n = len(events)
    ev_year_font = load_font(int(min(width, height) * (0.036 if portrait else 0.034)), kind="sans", bold=True)
    ev_label_font = load_font(int(min(width, height) * (0.032 if portrait else 0.028)), kind="serif", bold=False)

    if portrait:
        ax_x = int(width * 0.24)
        y_start = int(height * (0.37 if counter else 0.26))
        y_end = int(height * 0.72)
        cur_y = y_start + (y_end - y_start) * axis_prog
        draw.line([(ax_x, y_start), (ax_x, y_end)], fill=(*theme.ink_muted, 85), width=4)
        draw.line([(ax_x, y_start), (ax_x, cur_y)], fill=(*theme.accent, 240), width=6)

        for i, ev in enumerate(events):
            frac = i / max(1, n - 1) if n > 1 else 0.5
            ey = int(y_start + (y_end - y_start) * frac)
            ep = ease_out_back(segment_progress(t, 0.28 + frac * duration * 0.45, 0.78 + frac * duration * 0.45))
            if ep <= 0.01:
                continue
            r = int(11 * ep)
            draw.ellipse([ax_x - r - 4, ey - r - 4, ax_x + r + 4, ey + r + 4], fill=(*theme.bg, 255))
            draw.ellipse([ax_x - r, ey - r, ax_x + r, ey + r], fill=(*theme.gold, 255), outline=(*theme.ink, 220), width=2)
            # Card to the right
            cx0, cx1 = int(width * 0.31), int(width * 0.89)
            draw.rounded_rectangle(
                [cx0, ey - 32, cx1, ey + 34],
                radius=8,
                fill=(*theme.surface, int(235 * min(1.0, ep))),
                outline=(*theme.gold, int(145 * min(1.0, ep))),
                width=1,
            )
            draw.text((cx0 + 16, ey - 24), str(ev.get("year", "")), font=ev_year_font, fill=(*theme.accent, int(255 * min(1.0, ep))))
            draw.text((cx0 + 16, ey + 4), str(ev.get("label", ""))[:32], font=ev_label_font, fill=(*theme.ink, int(255 * min(1.0, ep))))
    else:
        ay = int(height * (0.58 if counter else 0.52))
        x_start = int(width * 0.11)
        x_end = int(width * 0.89)
        cur_x = x_start + (x_end - x_start) * axis_prog
        draw.line([(x_start, ay), (x_end, ay)], fill=(*theme.ink_muted, 85), width=4)
        draw.line([(x_start, ay), (cur_x, ay)], fill=(*theme.accent, 240), width=6)

        for i, ev in enumerate(events):
            frac = i / max(1, n - 1) if n > 1 else 0.5
            ex = int(x_start + (x_end - x_start) * frac)
            ep = ease_out_back(segment_progress(t, 0.25 + frac * duration * 0.45, 0.72 + frac * duration * 0.45))
            if ep <= 0.01:
                continue
            r = int(11 * ep)
            draw.ellipse([ex - r - 4, ay - r - 4, ex + r + 4, ay + r + 4], fill=(*theme.bg, 255))
            draw.ellipse([ex - r, ay - r, ex + r, ay + r], fill=(*theme.gold, 255), outline=(*theme.ink, 220), width=2)

            above = (i % 2 == 0)
            card_w = int((x_end - x_start) / max(3, n) * 0.92)
            card_w = max(165, min(240, card_w))
            card_h = 84
            cx0 = max(int(width * 0.04), min(int(width * 0.96) - card_w, ex - card_w // 2))
            cy0 = (ay - card_h - 32) if above else (ay + 32)
            stem_y0, stem_y1 = (cy0 + card_h, ay - r - 2) if above else (ay + r + 2, cy0)
            draw.line([(ex, stem_y0), (ex, stem_y1)], fill=(*theme.gold, int(200 * min(1.0, ep))), width=2)
            draw.rounded_rectangle(
                [cx0, cy0, cx0 + card_w, cy0 + card_h],
                radius=8,
                fill=(*theme.surface, int(242 * min(1.0, ep))),
                outline=(*theme.gold, int(170 * min(1.0, ep))),
                width=2,
            )
            year_txt = str(ev.get("year", ""))
            yb = draw.textbbox((0, 0), year_txt, font=ev_year_font)
            draw.text(
                (cx0 + (card_w - (yb[2] - yb[0])) // 2, cy0 + 8),
                year_txt,
                font=ev_year_font,
                fill=(*theme.accent, int(255 * min(1.0, ep))),
            )
            wrapped = textwrap.wrap(str(ev.get("label", "")), width=19)[:2]
            ly = cy0 + 38
            for ln in wrapped:
                lb = draw.textbbox((0, 0), ln, font=ev_label_font)
                draw.text(
                    (cx0 + (card_w - (lb[2] - lb[0])) // 2, ly),
                    ln,
                    font=ev_label_font,
                    fill=(*theme.ink, int(255 * min(1.0, ep))),
                )
                ly += int(ev_label_font.size * 1.15)

    return img
