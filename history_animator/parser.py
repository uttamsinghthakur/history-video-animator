"""Parse JSON, YAML, or structured Markdown history scripts into VideoSpec."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from .models import SceneSpec, VideoSpec


def _build_video_spec(raw: dict[str, Any]) -> VideoSpec:
    scenes_raw = raw.get("scenes", [])
    if not isinstance(scenes_raw, list) or not scenes_raw:
        raise ValueError("Script must define a non-empty 'scenes' list.")

    scenes: list[SceneSpec] = []
    for idx, item in enumerate(scenes_raw):
        if not isinstance(item, dict):
            raise ValueError(f"Scene #{idx + 1} must be an object.")
        scene_type = str(item.get("type", "chapter")).lower().strip()
        if scene_type not in {"chapter", "map", "timeline", "slide"}:
            raise ValueError(f"Unsupported scene type '{scene_type}' in scene #{idx + 1}.")
        scenes.append(
            SceneSpec(
                id=str(item.get("id") or f"scene_{idx + 1:02d}"),
                type=scene_type,
                title=str(item.get("title", "")),
                subtitle=str(item.get("subtitle", "")),
                date_label=str(item.get("date_label", item.get("date", ""))),
                narration=str(item.get("narration", "")),
                duration=float(item.get("duration", 5.0)),
                transition_in=float(item.get("transition_in", 0.45)),
                data=dict(item.get("data", {})),
            )
        )

    return VideoSpec(
        title=str(raw.get("title", "Untitled History Video")),
        subtitle=str(raw.get("subtitle", "")),
        preset=str(raw.get("preset", "youtube")),
        theme=str(raw.get("theme", "parchment")),
        voice=str(raw.get("voice", "en-US-AndrewNeural")),
        enable_tts=bool(raw.get("enable_tts", True)),
        enable_subtitles=bool(raw.get("enable_subtitles", True)),
        scenes=scenes,
        metadata=dict(raw.get("metadata", {})),
    )


def parse_markdown_script(text: str) -> VideoSpec:
    """Parse a lightweight Markdown history script.

    Format:
        ---
        title: The Silk Road
        preset: youtube
        theme: parchment
        ---

        ## [chapter | 200 BCE] Origins of Trade
        Narration text goes here...

        ## [slide | 130 BCE | art=caravan] Zhang Qian's Journey
        Narration text goes here...
    """
    meta: dict[str, Any] = {}
    body = text.strip()
    if body.startswith("---"):
        parts = body.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].strip()

    header_re = re.compile(r"^##\s+\[([^\]]+)\]\s*(.+)$", re.MULTILINE)
    matches = list(header_re.finditer(body))
    if not matches:
        raise ValueError("Markdown script must contain at least one '## [type | date] Title' section.")

    scenes: list[dict[str, Any]] = []
    for i, match in enumerate(matches):
        bracket = [p.strip() for p in match.group(1).split("|")]
        title = match.group(2).strip()
        scene_type = bracket[0].lower() if bracket else "chapter"
        date_label = bracket[1] if len(bracket) > 1 and "=" not in bracket[1] else ""
        data: dict[str, Any] = {}
        for token in bracket[1:]:
            if "=" in token:
                k, v = token.split("=", 1)
                data[k.strip()] = v.strip()

        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        narration_lines = []
        for line in body[start:end].strip().splitlines():
            stripped = line.strip()
            if stripped.startswith("- "):
                data.setdefault("bullets", []).append(stripped[2:].strip())
            elif stripped.startswith("duration:"):
                try:
                    data["_duration"] = float(stripped.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif stripped.startswith("image:"):
                data["image"] = stripped.split(":", 1)[1].strip()
            elif stripped:
                narration_lines.append(stripped)

        narration = " ".join(narration_lines)
        duration = float(data.pop("_duration", max(4.2, len(narration.split()) / 2.4)))
        scenes.append(
            {
                "id": f"scene_{i + 1:02d}",
                "type": scene_type,
                "title": title,
                "date_label": date_label,
                "narration": narration,
                "duration": duration,
                "data": data,
            }
        )

    meta["scenes"] = scenes
    return _build_video_spec(meta)


def load_script(path: str | Path) -> VideoSpec:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Script not found: {p}")
    text = p.read_text(encoding="utf-8")
    suffix = p.suffix.lower()
    if suffix == ".json":
        return _build_video_spec(json.loads(text))
    if suffix in {".yaml", ".yml"}:
        return _build_video_spec(yaml.safe_load(text))
    if suffix in {".md", ".markdown"}:
        return parse_markdown_script(text)
    raise ValueError(f"Unsupported script extension '{suffix}'. Use .json, .yaml, .yml, or .md.")
