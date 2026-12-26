"""Dataclasses and presets describing a history animation project."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class VideoPreset:
    name: str
    width: int
    height: int
    fps: int = 30
    orientation: str = "landscape"


PRESETS: dict[str, VideoPreset] = {
    "youtube": VideoPreset(name="youtube", width=1280, height=720, fps=24, orientation="landscape"),
    "youtube_1080p": VideoPreset(name="youtube_1080p", width=1920, height=1080, fps=30, orientation="landscape"),
    "shorts": VideoPreset(name="shorts", width=720, height=1280, fps=24, orientation="portrait"),
    "shorts_1080p": VideoPreset(name="shorts_1080p", width=1080, height=1920, fps=30, orientation="portrait"),
}


@dataclass
class SceneSpec:
    id: str
    type: str  # "chapter" | "map" | "timeline" | "slide"
    title: str = ""
    subtitle: str = ""
    date_label: str = ""
    narration: str = ""
    duration: float = 5.0
    transition_in: float = 0.45
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class VideoSpec:
    title: str
    subtitle: str = ""
    preset: str = "youtube"
    theme: str = "parchment"
    voice: str = "en-US-AndrewNeural"
    enable_tts: bool = True
    enable_subtitles: bool = True
    scenes: list[SceneSpec] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def video_preset(self) -> VideoPreset:
        if self.preset not in PRESETS:
            raise ValueError(f"Unknown preset '{self.preset}'. Available: {', '.join(PRESETS)}")
        return PRESETS[self.preset]
