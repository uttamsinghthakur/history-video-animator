"""Procedural parchment, paper grain, vignette, and archival border generators."""

from __future__ import annotations

import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

from .theme import Theme


@lru_cache(maxsize=8)
def _grain_field(width: int, height: int, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coarse = rng.normal(0.0, 1.0, (max(8, height // 12), max(8, width // 12))).astype(np.float32)
    coarse_img = Image.fromarray(((coarse * 0.25 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize(
        (width, height), Image.Resampling.BICUBIC
    )
    coarse_arr = (np.asarray(coarse_img, dtype=np.float32) / 255.0 - 0.5) * 2.0
    fine = rng.normal(0.0, 0.35, (height, width)).astype(np.float32)
    return (coarse_arr * 0.72 + fine * 0.28).clip(-1.0, 1.0)


@lru_cache(maxsize=8)
def make_parchment_background(width: int, height: int, theme: Theme, ornate: bool = True) -> Image.Image:
    """Create a rich, textured archival canvas with radial vignette and fine rules."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = (xx / max(1, width - 1)) * 2.0 - 1.0
    ny = (yy / max(1, height - 1)) * 2.0 - 1.0
    radius = np.sqrt(nx * nx * 0.85 + ny * ny * 1.15)
    vignette = np.clip((radius - 0.32) / 1.05, 0.0, 1.0) ** 1.45

    grain = _grain_field(width, height)
    bg = np.array(theme.bg, dtype=np.float32)
    bg_alt = np.array(theme.bg_alt, dtype=np.float32)

    img_arr = bg[None, None, :] * (1.0 - vignette[:, :, None] * 0.55) + bg_alt[None, None, :] * (
        vignette[:, :, None] * 0.55
    )
    strength = 12.0 if theme.name != "imperial" else 8.0
    img_arr = np.clip(img_arr + grain[:, :, None] * strength, 0, 255).astype(np.uint8)
    img = Image.fromarray(img_arr, mode="RGB")

    if ornate:
        draw = ImageDraw.Draw(img, "RGBA")
        pad = max(18, int(min(width, height) * 0.032))
        inner = pad + 8
        c_outer = (*theme.gold, 150)
        c_inner = (*theme.ink_muted, 95)
        draw.rectangle([pad, pad, width - pad, height - pad], outline=c_outer, width=2)
        draw.rectangle([inner, inner, width - inner, height - inner], outline=c_inner, width=1)
        # Subtle corner diamonds
        for cx, cy in [
            (pad, pad),
            (width - pad, pad),
            (pad, height - pad),
            (width - pad, height - pad),
        ]:
            r = 5
            draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(*theme.gold, 210))
    return img


def draw_compass_rose(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: tuple[int, int, int]) -> None:
    """Draw a minimal antique cartographic compass rose."""
    c_main = (*color, 185)
    c_soft = (*color, 95)
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=c_soft, width=2)
    draw.ellipse(
        [cx - int(radius * 0.72), cy - int(radius * 0.72), cx + int(radius * 0.72), cy + int(radius * 0.72)],
        outline=c_soft,
        width=1,
    )
    for angle_deg in (0, 90, 180, 270):
        ang = math.radians(angle_deg)
        tip = (cx + math.sin(ang) * radius * 0.92, cy - math.cos(ang) * radius * 0.92)
        left = (cx + math.sin(ang - math.pi / 2) * radius * 0.16, cy - math.cos(ang - math.pi / 2) * radius * 0.16)
        right = (cx + math.sin(ang + math.pi / 2) * radius * 0.16, cy - math.cos(ang + math.pi / 2) * radius * 0.16)
        draw.polygon([tip, right, (cx, cy)], fill=c_main)
        draw.polygon([tip, left, (cx, cy)], fill=(*color, 75))
    for angle_deg in (45, 135, 225, 315):
        ang = math.radians(angle_deg)
        tip = (cx + math.sin(ang) * radius * 0.62, cy - math.cos(ang) * radius * 0.62)
        draw.line([(cx, cy), tip], fill=c_soft, width=2)


def draw_ornamental_divider(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    half_width: int,
    color: tuple[int, int, int],
    progress: float = 1.0,
) -> None:
    hw = max(0, int(half_width * progress))
    if hw <= 2:
        return
    c = (*color, 210)
    draw.line([(cx - hw, cy), (cx - 10, cy)], fill=c, width=2)
    draw.line([(cx + 10, cy), (cx + hw, cy)], fill=c, width=2)
    r = max(2, int(6 * min(1.0, progress * 1.4)))
    draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=c)
