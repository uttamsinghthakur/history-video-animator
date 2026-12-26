"""Edge TTS narration generator with word-level timestamps and offline fallback."""

from __future__ import annotations

import asyncio
import math
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass
class WordTiming:
    word: str
    start: float
    end: float


@dataclass
class NarrationResult:
    audio_path: Path | None
    duration: float
    words: list[WordTiming]
    provider: str  # "edge-tts" | "silent-fallback"


def estimate_word_timings(text: str, total_duration: float, lead_in: float = 0.25) -> list[WordTiming]:
    tokens = text.split()
    if not tokens:
        return []
    usable = max(0.5, total_duration - lead_in - 0.2)
    weights = [max(2, len(tok.strip(".,;:!?\"'"))) for tok in tokens]
    total_w = sum(weights)
    cursor = lead_in
    timings: list[WordTiming] = []
    for tok, w in zip(tokens, weights):
        dur = usable * (w / total_w)
        timings.append(WordTiming(word=tok, start=cursor, end=cursor + dur))
        cursor += dur
    return timings


def _probe_duration(path: Path) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=10,
        ).strip()
        return float(out)
    except Exception:
        return 0.0


def _write_silent_wav(path: Path, duration: float, sample_rate: int = 24000, ambient: bool = True) -> None:
    """Create a valid WAV track (optionally with an ultra-subtle warm drone) for offline rendering."""
    n_samples = max(1, int(duration * sample_rate))
    import struct

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        if not ambient:
            wf.writeframes(b"\x00\x00" * n_samples)
            return
        chunk = bytearray()
        fade_len = min(int(sample_rate * 0.4), n_samples // 2)
        for i in range(n_samples):
            t = i / sample_rate
            env = 1.0
            if i < fade_len:
                env = i / max(1, fade_len)
            elif i > n_samples - fade_len:
                env = (n_samples - i) / max(1, fade_len)
            # Gentle documentary harmonic bed (-34 dB)
            sample = (
                0.014 * math.sin(2.0 * math.pi * 110.0 * t)
                + 0.008 * math.sin(2.0 * math.pi * 164.81 * t)
                + 0.005 * math.sin(2.0 * math.pi * 220.0 * t)
            ) * env
            chunk += struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767))
        wf.writeframes(bytes(chunk))


async def _edge_tts_synthesize(text: str, voice: str, out_mp3: Path) -> list[WordTiming]:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, boundary="WordBoundary")
    words: list[WordTiming] = []
    with out_mp3.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                start = float(chunk["offset"]) / 10_000_000.0
                dur = float(chunk["duration"]) / 10_000_000.0
                words.append(WordTiming(word=str(chunk["text"]), start=start, end=start + max(0.05, dur)))
    return words


def synthesize_narration(
    text: str,
    out_dir: Path,
    scene_id: str,
    voice: str = "en-US-AndrewNeural",
    fallback_duration: float = 5.0,
    enable_tts: bool = True,
) -> NarrationResult:
    """Generate TTS audio and word timings; gracefully falls back offline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_text = text.strip()
    if not clean_text or not enable_tts:
        wav_path = out_dir / f"{scene_id}.wav"
        _write_silent_wav(wav_path, fallback_duration, ambient=True)
        return NarrationResult(
            audio_path=wav_path,
            duration=fallback_duration,
            words=estimate_word_timings(clean_text, fallback_duration),
            provider="silent-fallback",
        )

    mp3_path = out_dir / f"{scene_id}.mp3"
    try:
        words = asyncio.run(asyncio.wait_for(_edge_tts_synthesize(clean_text, voice, mp3_path), timeout=20.0))
        dur = _probe_duration(mp3_path)
        if dur > 0.2 and mp3_path.exists() and mp3_path.stat().st_size > 200:
            if not words:
                words = estimate_word_timings(clean_text, dur)
            return NarrationResult(
                audio_path=mp3_path,
                duration=max(fallback_duration, dur + 0.55),
                words=words,
                provider="edge-tts",
            )
    except Exception:
        pass

    wav_path = out_dir / f"{scene_id}.wav"
    _write_silent_wav(wav_path, fallback_duration, ambient=True)
    return NarrationResult(
        audio_path=wav_path,
        duration=fallback_duration,
        words=estimate_word_timings(clean_text, fallback_duration),
        provider="silent-fallback",
    )
