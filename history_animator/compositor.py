"""FFmpeg video compositor with crossfade transitions, narration audio, and kinetic subtitles."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .models import VideoSpec
from .scenes import render_scene_frame
from .subtitles import export_srt, render_kinetic_subtitles
from .theme import get_theme
from .tts import NarrationResult, synthesize_narration


def _concat_audio_tracks(tracks: list[tuple[Path, float]], out_wav: Path, sample_rate: int = 24000) -> Path:
    """Pad/trim each scene audio track to exact scene duration and concatenate cleanly."""
    with tempfile.TemporaryDirectory() as td:
        norm_paths: list[Path] = []
        for idx, (src, dur) in enumerate(tracks):
            dst = Path(td) / f"seg_{idx:03d}.wav"
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(src),
                "-af",
                f"apad=whole_dur={dur:.3f}",
                "-t",
                f"{dur:.3f}",
                "-ar",
                str(sample_rate),
                "-ac",
                "1",
                str(dst),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            norm_paths.append(dst)

        list_file = Path(td) / "concat.txt"
        list_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in norm_paths), encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c:a",
                "pcm_s16le",
                str(out_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return out_wav


def render_video(
    spec: VideoSpec,
    output_path: str | Path,
    *,
    preset_override: str | None = None,
    theme_override: str | None = None,
    enable_tts: bool | None = None,
    enable_subtitles: bool | None = None,
    export_srt_file: bool = True,
) -> dict[str, object]:
    """Render a VideoSpec to an H.264/AAC MP4 file."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is required on PATH to render videos.")

    if preset_override:
        spec.preset = preset_override
    if theme_override:
        spec.theme = theme_override
    use_tts = spec.enable_tts if enable_tts is None else enable_tts
    use_subs = spec.enable_subtitles if enable_subtitles is None else enable_subtitles

    preset = spec.video_preset
    theme = get_theme(spec.theme)
    portrait = preset.height > preset.width
    out_mp4 = Path(output_path).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="history_anim_") as tmp_dir:
        tmp = Path(tmp_dir)
        # 1. Prepare narration & exact durations
        narrations: list[NarrationResult] = []
        audio_tracks: list[tuple[Path, float]] = []
        srt_entries = []
        cursor = 0.0
        for scene in spec.scenes:
            res = synthesize_narration(
                scene.narration,
                tmp / "audio",
                scene.id,
                voice=spec.voice,
                fallback_duration=scene.duration,
                enable_tts=use_tts,
            )
            narrations.append(res)
            if res.audio_path is not None:
                audio_tracks.append((res.audio_path, res.duration))
            srt_entries.append((cursor, res.words))
            cursor += res.duration

        master_audio = tmp / "master.wav"
        _concat_audio_tracks(audio_tracks, master_audio)

        srt_path = None
        if export_srt_file:
            srt_path = out_mp4.with_suffix(".srt")
            export_srt(srt_entries, srt_path, max_words=5 if portrait else 9)

        # 2. Stream rendered frames directly to FFmpeg
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{preset.width}x{preset.height}",
            "-r",
            str(preset.fps),
            "-i",
            "-",
            "-i",
            str(master_audio),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        prev_last_frame: Image.Image | None = None
        total_frames = 0

        try:
            for s_idx, (scene, narr) in enumerate(zip(spec.scenes, narrations)):
                n_frames = max(1, int(round(narr.duration * preset.fps)))
                fade_frames = int(round(scene.transition_in * preset.fps)) if s_idx > 0 else 0
                last_frame: Image.Image | None = None
                for f_idx in range(n_frames):
                    t = f_idx / preset.fps
                    frame = render_scene_frame(scene, preset.width, preset.height, t, narr.duration, theme)
                    if use_subs and narr.words:
                        frame = render_kinetic_subtitles(frame, narr.words, t, theme, portrait=portrait)
                    if prev_last_frame is not None and f_idx < fade_frames:
                        alpha = (f_idx + 1) / (fade_frames + 1)
                        frame = Image.blend(prev_last_frame, frame, alpha)
                    proc.stdin.write(frame.tobytes())
                    last_frame = frame
                    total_frames += 1
                prev_last_frame = last_frame
        finally:
            proc.stdin.close()
            stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg encoding failed (exit {ret}):\n{stderr[-800:]}")

    providers = sorted({n.provider for n in narrations})
    return {
        "output": str(out_mp4),
        "srt": str(srt_path) if srt_path else None,
        "duration": round(cursor, 2),
        "frames": total_frames,
        "resolution": f"{preset.width}x{preset.height}",
        "fps": preset.fps,
        "audio_providers": providers,
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
    }
