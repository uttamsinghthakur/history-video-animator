# History Video Animator

Script-driven Python video generation and animation pipeline for historical explainers — supporting both **16:9 YouTube (`youtube`, `youtube_1080p`)** and **9:16 Shorts/Reels (`shorts`, `shorts_1080p`)** presets.

## Features

- **Animated Historical Maps (`map`)** — Embedded Mediterranean, Europe, North Africa, Levant, Persia, and India coastlines (zero network dependency), animated territory polygons, curved campaign/trade arrows, pulsing city markers, compass rose, and legends.
- **Illustrated Ken Burns Slides (`slide`)** — Smooth pan/zoom over custom PNG/JPG artwork or built-in procedural silhouettes (`colosseum`, `caravan`, `fleet`), archival framing, and animated bullet plaques.
- **Dynamic Timelines & Counters (`timeline`)** — Horizontal (16:9) or vertical (9:16) auto-adapting timelines with spring-eased milestones and live animated counters.
- **Chapter & Title Cards (`chapter`)** — Parchment textures, ornamental animated dividers, date pills, and EB Garamond / Inter typography.
- **Narration & Kinetic Subtitles** — Edge TTS neural narration with word-level boundary timestamps, word-highlighted burned-in captions, sidecar `.srt` export, and automatic offline silent/ambient fallback.
- **Multi-Format Scripts** — Author videos in **JSON**, **YAML**, or lightweight **Markdown**.
- **Themes** — `parchment` (warm archival), `imperial` (dark documentary), and `chronicle` (modern emerald/terracotta).

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Render 16:9 YouTube explainer
history-animate render examples/roman_expansion.json -o output/roman_expansion.mp4

# Render 9:16 Shorts/Reels video
history-animate render examples/roman_expansion_short.json -o output/roman_short.mp4

# Render from Markdown with a different theme
history-animate render examples/silk_road.md -o output/silk_road.mp4 --theme imperial

# Run offline without Edge TTS
history-animate render examples/roman_expansion.json -o output/roman_offline.mp4 --no-tts
```

## Project Structure

```text
history_animator/
├── cli.py              # CLI commands: render, init, list-presets, list-themes
├── compositor.py       # FFmpeg H.264/AAC pipe & crossfade transitions
├── models.py           # VideoSpec, SceneSpec & 16:9 / 9:16 presets
├── parser.py           # JSON, YAML, and Markdown script parsers
├── theme.py            # Color palettes & font resolver
├── textures.py         # Procedural parchment grain, compass rose, borders
├── assets.py           # Procedural fallback historical illustrations
├── tts.py              # Edge TTS synthesis + word timings + offline fallback
├── subtitles.py        # Kinetic word-highlighted subtitles & SRT export
├── data/geo_regions.json
└── scenes/
    ├── chapter.py
    ├── map_scene.py
    ├── timeline.py
    └── slide.py
```

## Testing

```bash
pytest -q
```
