"""Command-line interface for History Video Animator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compositor import render_video
from .models import PRESETS
from .parser import load_script
from .theme import THEMES


def _cmd_render(args: argparse.Namespace) -> int:
    spec = load_script(args.script)
    info = render_video(
        spec,
        args.output,
        preset_override=args.preset,
        theme_override=args.theme,
        enable_tts=False if args.no_tts else None,
        enable_subtitles=False if args.no_subtitles else None,
        export_srt_file=not args.no_srt,
    )
    print(json.dumps(info, indent=2))
    return 0


def _cmd_list_presets(_args: argparse.Namespace) -> int:
    for name, p in PRESETS.items():
        print(f"{name:14s} {p.width}x{p.height} @ {p.fps}fps ({p.orientation})")
    return 0


def _cmd_list_themes(_args: argparse.Namespace) -> int:
    for name in THEMES:
        print(name)
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    dest = Path(args.path)
    template = {
        "title": "My History Video",
        "subtitle": "A short animated chronicle",
        "preset": "youtube",
        "theme": "parchment",
        "enable_tts": True,
        "enable_subtitles": True,
        "scenes": [
            {
                "id": "intro",
                "type": "chapter",
                "date_label": "509 BCE",
                "title": "My History Video",
                "subtitle": "From humble beginnings to empire",
                "narration": "Every great chapter of history begins with a turning point.",
                "duration": 4.0,
                "data": {"kicker": "Historical Explainer"},
            }
        ],
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(template, indent=2), encoding="utf-8")
    print(f"Created starter script: {dest}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="history-animate", description="Generate animated history videos from scripts.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="Render a JSON/YAML/Markdown script to MP4.")
    p_render.add_argument("script", help="Path to script (.json, .yaml, .md)")
    p_render.add_argument("-o", "--output", required=True, help="Output MP4 path")
    p_render.add_argument("--preset", choices=list(PRESETS), help="Override preset (16:9 or 9:16)")
    p_render.add_argument("--theme", choices=list(THEMES), help="Override theme (parchment, imperial, chronicle)")
    p_render.add_argument("--no-tts", action="store_true", help="Skip Edge TTS and use ambient silent audio")
    p_render.add_argument("--no-subtitles", action="store_true", help="Disable burned-in kinetic subtitles")
    p_render.add_argument("--no-srt", action="store_true", help="Skip writing sidecar .srt file")
    p_render.set_defaults(func=_cmd_render)

    sub.add_parser("list-presets", help="List available video resolution presets.").set_defaults(func=_cmd_list_presets)
    sub.add_parser("list-themes", help="List available visual themes.").set_defaults(func=_cmd_list_themes)

    p_init = sub.add_parser("init", help="Create a starter JSON script.")
    p_init.add_argument("path", help="Destination JSON file path")
    p_init.set_defaults(func=_cmd_init)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
