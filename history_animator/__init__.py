"""History Video Animator: script-driven historical explainer video pipeline."""

from .models import PRESETS, VideoSpec, SceneSpec
from .parser import load_script
from .compositor import render_video

__all__ = ["PRESETS", "VideoSpec", "SceneSpec", "load_script", "render_video"]
__version__ = "0.1.0"
