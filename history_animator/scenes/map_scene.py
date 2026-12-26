"""Animated historical map scene with coastlines, territory fills, arrows, and city markers."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon
from PIL import Image, ImageDraw

from ..easing import ease_in_out_cubic, ease_out_cubic, pulse, segment_progress
from ..models import SceneSpec
from ..textures import draw_compass_rose
from ..theme import Theme, load_font


@lru_cache(maxsize=1)
def _load_geo_data() -> dict[str, Any]:
    path = Path(__file__).resolve().parent.parent / "data" / "geo_regions.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _geo_to_px(lon: float, lat: float, bounds: tuple[float, float, float, float], w: int, h: int) -> tuple[float, float]:
    min_lon, max_lon, min_lat, max_lat = bounds
    x = (lon - min_lon) / (max_lon - min_lon) * w
    y = (max_lat - lat) / (max_lat - min_lat) * h
    return x, y


def _hex_to_rgb(color: Any, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    if isinstance(color, (list, tuple)) and len(color) >= 3:
        return (int(color[0]), int(color[1]), int(color[2]))
    if isinstance(color, str) and color.startswith("#") and len(color) == 7:
        return (int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16))
    return fallback


@lru_cache(maxsize=12)
def _render_base_map(
    width: int,
    height: int,
    bounds: tuple[float, float, float, float],
    theme: Theme,
) -> Image.Image:
    """Render static ocean + coastline + graticule base map via Matplotlib once and cache."""
    geo = _load_geo_data()
    dpi = 100
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])

    ocean_col = tuple(c / 255.0 for c in theme.ocean)
    land_col = tuple(c / 255.0 for c in theme.land)
    coast_col = tuple(c / 255.0 for c in theme.coast)
    grid_col = tuple(c / 255.0 for c in theme.ink_muted)

    fig.patch.set_facecolor(ocean_col)
    ax.set_facecolor(ocean_col)
    min_lon, max_lon, min_lat, max_lat = bounds
    ax.set_xlim(min_lon, max_lon)
    ax.set_ylim(min_lat, max_lat)

    # Subtle cartographic graticule
    for lon in range(int(min_lon) - 10, int(max_lon) + 11, 10):
        ax.axvline(lon, color=grid_col, alpha=0.14, linewidth=0.8, linestyle="--")
    for lat in range(int(min_lat) - 10, int(max_lat) + 11, 10):
        ax.axhline(lat, color=grid_col, alpha=0.14, linewidth=0.8, linestyle="--")

    # Coastline landmass polygons
    for coords in geo.get("regions", {}).values():
        poly = MplPolygon(coords, closed=True, facecolor=land_col, edgecolor=coast_col, linewidth=1.6, zorder=2)
        ax.add_patch(poly)

    ax.axis("off")
    fig.canvas.draw()
    buf = fig.canvas.buffer_rgba()
    img = Image.frombuffer("RGBA", (width, height), buf, "raw", "RGBA", 0, 1).convert("RGB")
    plt.close(fig)
    return img


def _quadratic_curve(
    p0: tuple[float, float],
    p2: tuple[float, float],
    curvature: float = 0.22,
    steps: int = 40,
) -> list[tuple[float, float]]:
    mx, my = (p0[0] + p2[0]) / 2.0, (p0[1] + p2[1]) / 2.0
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    ctrl = (mx - dy * curvature, my + dx * curvature)
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        u = i / steps
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctrl[0] + u ** 2 * p2[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctrl[1] + u ** 2 * p2[1]
        pts.append((x, y))
    return pts


def render_map_frame(
    scene: SceneSpec,
    width: int,
    height: int,
    t: float,
    duration: float,
    theme: Theme,
) -> Image.Image:
    portrait = height > width
    default_bounds = (0.0, 26.0, 26.0, 50.0) if portrait else (-12.0, 42.0, 26.0, 54.0)
    raw_bounds = scene.data.get("bounds", default_bounds)
    bounds = (float(raw_bounds[0]), float(raw_bounds[1]), float(raw_bounds[2]), float(raw_bounds[3]))

    img = _render_base_map(width, height, bounds, theme).copy()
    draw = ImageDraw.Draw(img, "RGBA")
    geo = _load_geo_data()
    city_db: dict[str, list[float]] = geo.get("cities", {})

    # 1. Animated territory polygons
    territories = scene.data.get("territories", [])
    for idx, terr in enumerate(territories):
        coords = terr.get("polygon", [])
        if len(coords) < 3:
            continue
        start = float(terr.get("start", 0.15 + idx * 0.18)) * duration
        end = float(terr.get("end", min(1.0, 0.45 + idx * 0.18))) * duration
        p = ease_out_cubic(segment_progress(t, start, end))
        if p <= 0.01:
            continue
        col = _hex_to_rgb(terr.get("color"), theme.accent)
        pts = [_geo_to_px(lon, lat, bounds, width, height) for lon, lat in coords]
        draw.polygon(pts, fill=(*col, int(115 * p)), outline=(*col, int(235 * p)))
        draw.line(pts + [pts[0]], fill=(*col, int(240 * p)), width=3)

    # 2. Animated curved arrows (campaigns, trade routes, migrations)
    arrows = scene.data.get("arrows", [])
    for idx, arr in enumerate(arrows):
        src = arr.get("from")
        dst = arr.get("to")
        if isinstance(src, str):
            src = city_db.get(src)
        if isinstance(dst, str):
            dst = city_db.get(dst)
        if not src or not dst:
            continue
        start = float(arr.get("start", 0.25 + idx * 0.14)) * duration
        end = float(arr.get("end", min(1.0, 0.62 + idx * 0.14))) * duration
        p = ease_in_out_cubic(segment_progress(t, start, end))
        if p <= 0.02:
            continue
        p0 = _geo_to_px(float(src[0]), float(src[1]), bounds, width, height)
        p2 = _geo_to_px(float(dst[0]), float(dst[1]), bounds, width, height)
        curve = _quadratic_curve(p0, p2, curvature=float(arr.get("curve", 0.22)), steps=44)
        upto = max(2, int(len(curve) * p))
        seg = curve[:upto]
        col = _hex_to_rgb(arr.get("color"), theme.accent)
        draw.line(seg, fill=(*col, 240), width=max(4, int(min(width, height) * 0.009)), joint="curve")
        # Arrowhead
        tip = seg[-1]
        prev = seg[-2]
        ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
        ah = max(12, int(min(width, height) * 0.024))
        left = (tip[0] - ah * math.cos(ang - 0.5), tip[1] - ah * math.sin(ang - 0.5))
        right = (tip[0] - ah * math.cos(ang + 0.5), tip[1] - ah * math.sin(ang + 0.5))
        draw.polygon([tip, left, right], fill=(*col, 255))

    # 3. Pulsing city markers & labels
    cities = scene.data.get("cities", [])
    label_font = load_font(int(min(width, height) * (0.028 if portrait else 0.025)), kind="serif", bold=True)
    for idx, c in enumerate(cities):
        if isinstance(c, str):
            name = c
            coord = city_db.get(name)
        else:
            name = str(c.get("name", ""))
            coord = c.get("coord") or city_db.get(name)
        if not coord:
            continue
        p = ease_out_cubic(segment_progress(t, 0.1 + idx * 0.08, 0.48 + idx * 0.08))
        if p <= 0.02:
            continue
        cx, cy = _geo_to_px(float(coord[0]), float(coord[1]), bounds, width, height)
        pr = 7 + 8 * pulse(t + idx * 0.25, freq=1.2)
        draw.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], outline=(*theme.accent, int(130 * p)), width=2)
        r = 6
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*theme.gold, int(255 * p)), outline=(*theme.ink, int(255 * p)), width=2)
        tb = draw.textbbox((0, 0), name, font=label_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx, ty = cx + 10, cy - th // 2 - 2
        draw.rounded_rectangle([tx - 4, ty - 2, tx + tw + 6, ty + th + 4], radius=4, fill=(*theme.surface, int(215 * p)))
        draw.text((tx, ty), name, font=label_font, fill=(*theme.ink, int(255 * p)))

    # 4. Compass rose & archival frame
    pad = 16
    draw.rectangle([pad, pad, width - pad, height - pad], outline=(*theme.gold, 195), width=2)
    draw_compass_rose(
        draw,
        width - int(min(width, height) * 0.10),
        int(height * (0.20 if portrait else 0.14)),
        int(min(width, height) * 0.06),
        theme.ink,
    )

    # 5. Top-left title banner
    if scene.title:
        hp = ease_out_cubic(segment_progress(t, 0.0, 0.55))
        title_font = load_font(int(min(width, height) * (0.044 if portrait else 0.048)), kind="serif", bold=True)
        date_font = load_font(int(min(width, height) * 0.025), kind="sans", bold=True)
        tb = draw.textbbox((0, 0), scene.title, font=title_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        bw = max(tw + 44, 210)
        bh = th + (44 if scene.date_label else 26)
        bx0, by0 = 30, 28
        draw.rounded_rectangle(
            [bx0, by0, bx0 + bw, by0 + bh],
            radius=8,
            fill=(*theme.surface, int(238 * hp)),
            outline=(*theme.gold, int(210 * hp)),
            width=2,
        )
        y_cursor = by0 + 10
        if scene.date_label:
            draw.text((bx0 + 18, y_cursor), scene.date_label.upper(), font=date_font, fill=(*theme.accent, int(245 * hp)))
            y_cursor += date_font.size + 6
        draw.text((bx0 + 18, y_cursor), scene.title, font=title_font, fill=(*theme.ink, int(255 * hp)))

    # 6. Optional legend
    legend = scene.data.get("legend", [])
    if legend:
        lg_font = load_font(int(min(width, height) * 0.023), kind="sans", bold=True)
        row_h = lg_font.size + 10
        lw = 230
        lh = len(legend) * row_h + 18
        lx0 = 30
        ly0 = (by0 + bh + 14) if (portrait and scene.title) else (height - lh - int(height * 0.14))
        draw.rounded_rectangle([lx0, ly0, lx0 + lw, ly0 + lh], radius=8, fill=(*theme.surface, 226), outline=(*theme.gold, 175), width=1)
        for i, item in enumerate(legend):
            col = _hex_to_rgb(item.get("color"), theme.accent)
            ry = ly0 + 12 + i * row_h
            draw.rectangle([lx0 + 12, ry + 2, lx0 + 30, ry + lg_font.size], fill=(*col, 220))
            draw.text((lx0 + 40, ry), str(item.get("label", "")), font=lg_font, fill=(*theme.ink, 245))

    return img
