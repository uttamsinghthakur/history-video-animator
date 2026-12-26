"""Visual themes and cross-platform serif/sans font discovery."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from PIL import ImageFont


@dataclass(frozen=True)
class Theme:
    name: str
    bg: tuple[int, int, int]
    bg_alt: tuple[int, int, int]
    surface: tuple[int, int, int]
    ink: tuple[int, int, int]
    ink_muted: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_alt: tuple[int, int, int]
    gold: tuple[int, int, int]
    ocean: tuple[int, int, int]
    land: tuple[int, int, int]
    coast: tuple[int, int, int]
    subtitle_bg: tuple[int, int, int, int]
    subtitle_highlight: tuple[int, int, int]


THEMES: dict[str, Theme] = {
    "parchment": Theme(
        name="parchment",
        bg=(238, 224, 195),
        bg_alt=(219, 198, 158),
        surface=(247, 238, 218),
        ink=(44, 31, 20),
        ink_muted=(104, 81, 56),
        accent=(146, 39, 36),       # Roman crimson
        accent_alt=(36, 78, 114),   # Classical navy
        gold=(184, 134, 48),        # Aged brass
        ocean=(168, 193, 205),      # Muted cartographic sea
        land=(232, 214, 178),       # Warm map land
        coast=(112, 86, 59),        # Sepia coastline
        subtitle_bg=(28, 20, 14, 210),
        subtitle_highlight=(245, 201, 98),
    ),
    "imperial": Theme(
        name="imperial",
        bg=(22, 26, 34),
        bg_alt=(34, 41, 54),
        surface=(39, 46, 61),
        ink=(242, 234, 216),
        ink_muted=(179, 169, 149),
        accent=(196, 58, 52),
        accent_alt=(77, 136, 184),
        gold=(218, 175, 85),
        ocean=(27, 46, 66),
        land=(68, 66, 59),
        coast=(165, 145, 108),
        subtitle_bg=(10, 12, 18, 220),
        subtitle_highlight=(235, 192, 92),
    ),
    "chronicle": Theme(
        name="chronicle",
        bg=(242, 240, 234),
        bg_alt=(222, 218, 208),
        surface=(250, 249, 246),
        ink=(28, 30, 34),
        ink_muted=(95, 98, 105),
        accent=(26, 86, 76),        # Deep emerald
        accent_alt=(168, 92, 42),   # Terracotta
        gold=(172, 134, 52),
        ocean=(194, 212, 216),
        land=(236, 232, 222),
        coast=(92, 98, 94),
        subtitle_bg=(20, 22, 26, 215),
        subtitle_highlight=(130, 218, 192),
    ),
}


def get_theme(name: str) -> Theme:
    return THEMES.get(name, THEMES["parchment"])


@lru_cache(maxsize=16)
def _find_font_path(kind: str, bold: bool) -> str | None:
    if kind == "serif":
        candidates = (
            ["EB Garamond:style=Bold", "Liberation Serif:style=Bold", "DejaVu Serif:style=Bold", "FreeSerif:style=Bold"]
            if bold
            else ["EB Garamond:style=Regular", "Liberation Serif:style=Regular", "DejaVu Serif:style=Regular", "FreeSerif:style=Regular"]
        )
    else:
        candidates = (
            ["Inter:style=Bold", "Liberation Sans:style=Bold", "DejaVu Sans:style=Bold", "FreeSans:style=Bold"]
            if bold
            else ["Inter:style=Regular", "Liberation Sans:style=Regular", "DejaVu Sans:style=Regular", "FreeSans:style=Regular"]
        )

    for pattern in candidates:
        try:
            out = subprocess.check_output(
                ["fc-match", "-f", "%{file}", pattern],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            if out and Path(out).exists():
                return out
        except Exception:
            continue
    return None


@lru_cache(maxsize=64)
def load_font(size: int, kind: str = "serif", bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = _find_font_path(kind, bold)
    if path:
        try:
            return ImageFont.truetype(path, max(10, int(size)))
        except Exception:
            pass
    return ImageFont.load_default()
