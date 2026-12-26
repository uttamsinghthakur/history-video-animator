"""Kinetic word-highlighted subtitle renderer and SRT exporter."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

from .theme import Theme, load_font
from .tts import WordTiming


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def chunk_words(words: list[WordTiming], max_words: int = 8) -> list[list[WordTiming]]:
    if not words:
        return []
    chunks: list[list[WordTiming]] = []
    cur: list[WordTiming] = []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w.word.endswith((".", "!", "?", ";")):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def export_srt(scene_entries: list[tuple[float, list[WordTiming]]], out_path: Path, max_words: int = 8) -> Path:
    """Write standard SRT subtitles from (scene_start_offset, words) pairs."""
    lines: list[str] = []
    idx = 1
    for offset, words in scene_entries:
        for group in chunk_words(words, max_words=max_words):
            start = offset + group[0].start
            end = offset + max(group[-1].end, group[0].start + 0.6)
            text = " ".join(w.word for w in group)
            lines.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n{text}\n")
            idx += 1
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def render_kinetic_subtitles(
    img: Image.Image,
    words: list[WordTiming],
    t: float,
    theme: Theme,
    portrait: bool = False,
) -> Image.Image:
    """Overlay kinetic captions highlighting the currently spoken word."""
    if not words:
        return img
    max_words = 5 if portrait else 9
    groups = chunk_words(words, max_words=max_words)
    active_group: list[WordTiming] | None = None
    for g in groups:
        if g[0].start - 0.12 <= t <= g[-1].end + 0.28:
            active_group = g
            break
    if active_group is None:
        return img

    w, h = img.size
    font_size = int(h * (0.028 if portrait else 0.036))
    font = load_font(font_size, kind="sans", bold=True)
    draw = ImageDraw.Draw(img, "RGBA")

    # Measure tokens for centered layout
    space_w = draw.textbbox((0, 0), " ", font=font)[2]
    widths = [draw.textbbox((0, 0), wt.word, font=font)[2] for wt in active_group]
    total_w = sum(widths) + space_w * max(0, len(active_group) - 1)
    max_line_w = int(w * (0.86 if portrait else 0.80))

    # Wrap into 2 lines if needed
    lines: list[list[tuple[WordTiming, int]]] = [[]]
    cur_w = 0
    for wt, tw in zip(active_group, widths):
        add = tw if not lines[-1] else space_w + tw
        if cur_w + add > max_line_w and lines[-1]:
            lines.append([])
            cur_w = 0
            add = tw
        lines[-1].append((wt, tw))
        cur_w += add

    line_h = int(font_size * 1.38)
    box_h = len(lines) * line_h + 18
    box_w = min(int(w * 0.92), max(sum(tw for _, tw in ln) + space_w * max(0, len(ln) - 1) for ln in lines) + 42)
    y_bottom = int(h * (0.86 if portrait else 0.945))
    x0 = (w - box_w) // 2
    y0 = y_bottom - box_h

    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=12, fill=theme.subtitle_bg)

    y = y0 + 9
    for ln in lines:
        lw = sum(tw for _, tw in ln) + space_w * max(0, len(ln) - 1)
        x = (w - lw) // 2
        for wt, tw in ln:
            is_active = wt.start <= t <= wt.end + 0.08
            color = (*theme.subtitle_highlight, 255) if is_active else (248, 246, 240, 240)
            # Subtle shadow
            draw.text((x + 1, y + 1), wt.word, font=font, fill=(0, 0, 0, 180))
            draw.text((x, y), wt.word, font=font, fill=color)
            x += tw + space_w
        y += line_h
    return img
