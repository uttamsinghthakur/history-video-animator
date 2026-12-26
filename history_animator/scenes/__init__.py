"""Scene renderer dispatch registry."""

from __future__ import annotations

from typing import Callable
from PIL import Image

from ..models import SceneSpec
from ..theme import Theme
from .chapter import render_chapter_frame
from .map_scene import render_map_frame
from .slide import render_slide_frame
from .timeline import render_timeline_frame

RendererFn = Callable[[SceneSpec, int, int, float, float, Theme], Image.Image]

RENDERERS: dict[str, RendererFn] = {
    "chapter": render_chapter_frame,
    "map": render_map_frame,
    "timeline": render_timeline_frame,
    "slide": render_slide_frame,
}


def render_scene_frame(
    scene: SceneSpec,
    width: int,
    height: int,
    t: float,
    duration: float,
    theme: Theme,
) -> Image.Image:
    renderer = RENDERERS.get(scene.type, render_chapter_frame)
    return renderer(scene, width, height, t, duration, theme)
