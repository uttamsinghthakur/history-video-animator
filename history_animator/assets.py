"""Procedural historical illustration generator (fallback when no custom PNG is passed)."""

from __future__ import annotations

import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

from .theme import Theme


def _vertical_gradient(w: int, h: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    t = np.array(top, dtype=np.float32)[None, None, :]
    b = np.array(bottom, dtype=np.float32)[None, None, :]
    arr = np.clip(t * (1.0 - y) + b * y, 0, 255).astype(np.uint8)
    arr = np.repeat(arr, w, axis=1)
    return Image.fromarray(arr, mode="RGB")


@lru_cache(maxsize=16)
def generate_artwork(kind: str, width: int, height: int, theme: Theme) -> Image.Image:
    """Create atmospheric, painterly silhouette art suitable for Ken Burns slides."""
    kind = (kind or "colosseum").lower()
    if kind in {"caravan", "silk_road", "desert"}:
        sky_top = (180, 128, 86) if theme.name != "imperial" else (30, 32, 54)
        sky_bot = (242, 198, 128) if theme.name != "imperial" else (142, 92, 62)
        img = _vertical_gradient(width, height, sky_top, sky_bot)
        draw = ImageDraw.Draw(img, "RGBA")
        # Low sun
        sx, sy, sr = int(width * 0.68), int(height * 0.42), int(min(width, height) * 0.13)
        for k, a in [(2.1, 24), (1.5, 42), (1.0, 175)]:
            rr = int(sr * k)
            draw.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(255, 224, 152, a))
        # Distant dunes
        for layer, (amp, base, col) in enumerate(
            [
                (0.07, 0.60, (148, 96, 62, 210)),
                (0.09, 0.69, (108, 66, 40, 235)),
                (0.06, 0.78, (64, 38, 22, 255)),
            ]
        ):
            pts = [(0, height)]
            for x in range(0, width + 16, 16):
                y = height * base + math.sin(x / width * 5.2 + layer * 1.9) * height * amp
                pts.append((x, y))
            pts.append((width, height))
            draw.polygon(pts, fill=col)
        # Stylized caravan silhouettes
        for i in range(4):
            cx = int(width * (0.24 + i * 0.12))
            cy = int(height * 0.73 - math.sin(cx / width * 5.2 + 3.8) * height * -0.04)
            s = int(min(width, height) * 0.042)
            draw.ellipse([cx - s, cy - s // 2, cx + s, cy + s // 3], fill=(28, 16, 10, 255))
            draw.ellipse([cx - s // 2, cy - int(s * 0.9), cx + s // 3, cy - s // 4], fill=(28, 16, 10, 255))
            draw.line([(cx + s, cy - s // 4), (cx + int(s * 1.4), cy - int(s * 0.7))], fill=(28, 16, 10, 255), width=max(3, s // 5))
            for lx in (-s // 2, 0, s // 2):
                draw.line([(cx + lx, cy), (cx + lx, cy + int(s * 0.95))], fill=(28, 16, 10, 255), width=max(2, s // 7))
        return img

    if kind in {"fleet", "navy", "sea", "trireme"}:
        sky_top = (68, 92, 118) if theme.name != "imperial" else (18, 26, 44)
        sky_bot = (196, 178, 148) if theme.name != "imperial" else (78, 92, 116)
        img = _vertical_gradient(width, height, sky_top, sky_bot)
        draw = ImageDraw.Draw(img, "RGBA")
        # Sea horizon
        hy = int(height * 0.62)
        draw.rectangle([0, hy, width, height], fill=(38, 66, 88, 255))
        # Sun glow
        sx, sr = int(width * 0.5), int(min(width, height) * 0.12)
        for k, a in [(2.2, 22), (1.4, 48), (1.0, 190)]:
            rr = int(sr * k)
            draw.ellipse([sx - rr, hy - rr, sx + rr, hy + rr], fill=(252, 214, 142, a))
        # Waves
        for i in range(6):
            wy = hy + int((height - hy) * (i + 1) / 7)
            pts = [(x, wy + math.sin(x * 0.025 + i) * 7) for x in range(0, width + 18, 18)]
            draw.line(pts, fill=(140, 175, 195, 55), width=2)
        # Ancient galleys
        for bx, by, scale in [(width * 0.34, hy + 28, 1.0), (width * 0.66, hy + 48, 0.78)]:
            sw = int(min(width, height) * 0.22 * scale)
            sh = int(sw * 0.22)
            hull = [(bx - sw // 2, by), (bx + sw // 2, by), (bx + sw * 0.36, by + sh), (bx - sw * 0.38, by + sh)]
            draw.polygon(hull, fill=(22, 24, 30, 255))
            # Mast + curved sail
            draw.line([(bx, by), (bx, by - int(sw * 0.65))], fill=(22, 24, 30, 255), width=max(3, int(4 * scale)))
            sail = [
                (bx - sw * 0.26, by - sw * 0.52),
                (bx + sw * 0.26, by - sw * 0.52),
                (bx + sw * 0.32, by - sw * 0.18),
                (bx - sw * 0.18, by - sw * 0.18),
            ]
            draw.polygon(sail, fill=(235, 222, 192, 240))
            draw.line([(bx - sw * 0.08, by - sw * 0.35), (bx + sw * 0.14, by - sw * 0.35)], fill=(146, 39, 36, 200), width=max(4, int(10 * scale)))
        return img

    # Default: classical Roman arches / aqueduct / columns at golden hour
    sky_top = (118, 86, 68) if theme.name != "imperial" else (24, 24, 38)
    sky_bot = (228, 190, 134) if theme.name != "imperial" else (120, 72, 58)
    img = _vertical_gradient(width, height, sky_top, sky_bot)
    draw = ImageDraw.Draw(img, "RGBA")

    # Radiant sun
    sx, sy, sr = int(width * 0.52), int(height * 0.48), int(min(width, height) * 0.18)
    for k, a in [(2.2, 20), (1.5, 42), (1.0, 140)]:
        rr = int(sr * k)
        draw.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(255, 224, 158, a))

    # Distant rolling hills
    pts = [(0, height)]
    for x in range(0, width + 16, 16):
        pts.append((x, height * 0.66 + math.sin(x / width * 6.0) * height * 0.045))
    pts.append((width, height))
    draw.polygon(pts, fill=(92, 66, 48, 205))

    # Aqueduct / Colosseum arcade silhouette
    base_y = int(height * 0.78)
    top_y = int(height * 0.42)
    arch_color = (42, 28, 20, 255)
    num_arches = 7
    arch_w = width // num_arches
    draw.rectangle([0, top_y, width, top_y + int(height * 0.06)], fill=arch_color)
    draw.rectangle([0, base_y, width, height], fill=(32, 20, 14, 255))
    for i in range(num_arches + 1):
        px = i * arch_w
        pillar_w = max(14, int(arch_w * 0.24))
        draw.rectangle([px - pillar_w // 2, top_y, px + pillar_w // 2, base_y], fill=arch_color)
        if i < num_arches:
            ax0 = px + pillar_w // 2
            ax1 = (i + 1) * arch_w - pillar_w // 2
            ay_mid = int(top_y + height * 0.16)
            draw.pieslice([ax0, ay_mid - (ax1 - ax0) // 2, ax1, ay_mid + (ax1 - ax0) // 2], 180, 360, fill=arch_color)
            # Carve warm sky inner arch via smaller ellipse
            in_pad = int((ax1 - ax0) * 0.08)
            sky_col = (232, 196, 142, 220) if theme.name != "imperial" else (96, 68, 60, 220)
            draw.pieslice(
                [ax0 + in_pad, ay_mid - (ax1 - ax0) // 2 + in_pad, ax1 - in_pad, ay_mid + (ax1 - ax0) // 2],
                180,
                360,
                fill=sky_col,
            )
    # Subtle Roman ground columns & road
    draw.polygon(
        [(width * 0.36, height), (width * 0.64, height), (width * 0.54, base_y), (width * 0.46, base_y)],
        fill=(68, 48, 34, 210),
    )
    return img
