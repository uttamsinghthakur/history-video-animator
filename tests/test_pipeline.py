"""Unit and smoke tests for History Video Animator."""

from pathlib import Path

from history_animator.compositor import render_video
from history_animator.parser import load_script
from history_animator.scenes import render_scene_frame
from history_animator.theme import get_theme

ROOT = Path(__file__).resolve().parent.parent


def test_load_json_and_markdown_scripts():
    roman = load_script(ROOT / "examples" / "roman_expansion.json")
    assert roman.preset == "youtube"
    assert len(roman.scenes) == 4

    silk = load_script(ROOT / "examples" / "silk_road.md")
    assert silk.title == "The Silk Road"
    assert len(silk.scenes) == 2
    assert silk.scenes[1].data.get("art") == "caravan"


def test_all_scene_types_render_frames():
    spec = load_script(ROOT / "examples" / "roman_expansion.json")
    theme = get_theme(spec.theme)
    for scene in spec.scenes:
        img = render_scene_frame(scene, 640, 360, t=1.2, duration=4.0, theme=theme)
        assert img.size == (640, 360)
        assert img.mode == "RGB"


def test_end_to_end_render_offline(tmp_path: Path):
    spec = load_script(ROOT / "examples" / "silk_road.md")
    for s in spec.scenes:
        s.duration = 0.6
    out = tmp_path / "smoke.mp4"
    info = render_video(spec, out, enable_tts=False, export_srt_file=True)
    assert out.exists() and out.stat().st_size > 10_000
    assert Path(info["srt"]).exists()
    assert info["frames"] > 0
