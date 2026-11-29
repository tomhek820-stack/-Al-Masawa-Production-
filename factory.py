"""Al-Masawa Production video factory.

CPU path: licensed real video clips from Wikimedia Commons + Edge TTS + FFmpeg.
Optional GPU path: Wan2.2 TI2V-5B, only when a compatible local runner is prepared.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from pathlib import Path
from typing import Iterable

import edge_tts
import requests

VOICE = "ar-SA-HamedNeural"

def run(command: list[str], *, cwd: Path | None = None) -> None:
    subprocess.run(command, cwd=str(cwd) if cwd else None, check=True)

def probe_duration(path: Path) -> float:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True)
    return float(result.stdout.strip())

def split_scenes(narration: str) -> list[str]:
    normalized = narration.replace("\r\n", "\n").replace("\r", "\n").replace("\\n", "\n")
    return [re.sub(r"\s+", " ", line).strip() for line in normalized.splitlines() if line.strip()]

def build_visual_prompt(topic: str, narration: str, index: int) -> str:
    subject = " ".join((topic.strip(), narration.strip()))
    return (
        "Photorealistic live-action documentary footage, not animation or illustration. "
        "One coherent cinematic shot for a vertical 9:16 technology documentary. "
        "Show this real-world subject: " + subject + ". "
        "Believable physical environments, natural movement, authentic materials, realistic lighting, "
        "subtle cinematic camera movement, physically plausible motion and detailed composition. "
        "Shot " + str(index) + ". No captions, subtitles, logos, watermarks, UI text, collage, "
        "slideshow or still-image pan effect."
    )

def wan_python() -> str:
    return os.getenv("WAN2_2_PYTHON", sys.executable)


def gpu_wan_ready() -> bool:
    repo = Path(os.getenv("WAN2_2_REPO", "/opt/Wan2.2"))
    ckpt = Path(os.getenv("WAN2_2_CKPT", "/opt/models/Wan2.2-TI2V-5B"))
    python = wan_python()
    if not (repo.joinpath("generate.py").is_file() and ckpt.is_dir() and shutil.which(python)):
        return False
    check = subprocess.run(
        [python, "-c",
         "import torch; p=torch.cuda.get_device_properties(0); "
         "print('READY' if torch.cuda.is_available() and p.total_memory >= 24*1024**3 else 'NO')"],
        capture_output=True, text=True,
    )
    return check.returncode == 0 and "READY" in check.stdout


def generate_wan_clip(prompt: str, destination: Path) -> Path:
    repo = Path(os.getenv("WAN2_2_REPO", "/opt/Wan2.2"))
    ckpt = Path(os.getenv("WAN2_2_CKPT", "/opt/models/Wan2.2-TI2V-5B"))
    if not gpu_wan_ready():
        raise RuntimeError("Wan2.2 requires its configured Python environment, CUDA and at least 24GB GPU VRAM.")
    command = [
        wan_python(), "generate.py", "--task", "ti2v-5B",
        "--size", "704*1280", "--ckpt_dir", str(ckpt),
        "--offload_model", "True", "--convert_model_dtype", "--t5_cpu",
        "--prompt", "Photorealistic cinematic documentary footage, vertical portrait framing. " + prompt,
        "--save_file", str(destination),
    ]
    run(command, cwd=repo)
    if not destination.is_file() or destination.stat().st_size < 4096:
        raise RuntimeError("Wan2.2 completed without producing a valid video file.")
    return destination


async def synthesize_voice(text: str, destination: Path) -> list[dict]:
    communicate = edge_tts.Communicate(text, VOICE, rate="-5%", boundary="WordBoundary")
    boundaries: list[dict] = []
    with destination.open("wb") as audio:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "offset": int(chunk["offset"]),
                    "duration": int(chunk["duration"]),
                    "text": str(chunk["text"]),
                })
    if not destination.is_file() or destination.stat().st_size < 1024:
        raise RuntimeError("Edge TTS returned no usable audio.")
    return boundaries


def ass_timestamp(seconds: float) -> str:
    centiseconds = max(0, round(seconds * 100))
    hours, rem = divmod(centiseconds, 360000)
    minutes, rem = divmod(rem, 6000)
    whole_seconds, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{whole_seconds:02d}.{cs:02d}"


def write_subtitles(word_timings: list[list[dict]], scene_durations: list[float], path: Path) -> None:
    header = """[Script Info]
Title: Al-Masawa Production — word-synchronized Arabic captions
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Arabic,Noto Naskh Arabic,60,&H00FFFFFF,&H0000FFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,80,80,170,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    scene_start = 0.0
    rows = []
    for boundaries, scene_duration in zip(word_timings, scene_durations):
        for item in boundaries:
            word = str(item.get("text", "")).strip()
            if not word:
                continue
            offset = max(0.0, int(item.get("offset", 0)) / 10_000_000)
            duration = max(0.05, int(item.get("duration", 0)) / 10_000_000)
            start = min(scene_start + offset, scene_start + scene_duration)
            end = min(start + duration, scene_start + scene_duration)
            safe = word.replace("{", "(").replace("}", ")").replace("\n", " ")
            if end > start:
                rows.append(
                    f"Dialogue: 0,{ass_timestamp(start)},{ass_timestamp(end)},Arabic,,0,0,0,,{safe}"
                )
        scene_start += scene_duration
    if not rows:
        raise RuntimeError("Edge TTS did not return word-boundary metadata for subtitles.")
    path.write_text(header + "\n".join(rows) + "\n", encoding="utf-8")


def render_video(topic: str, narration: str, mode: str, output: Path) -> Path:
    """Generate every visual scene with Wan2.2; internet footage is forbidden."""
    if mode not in {"ai", "auto", "wan"}:
        raise ValueError("AI-generated video only. Commons, stock and internet clips are disabled.")
    if not gpu_wan_ready():
        raise RuntimeError(
            "AI video generation unavailable: configure a self-hosted NVIDIA runner with Wan2.2, "
            "CUDA, local model weights and at least 24GB VRAM. No internet-footage or still-image fallback exists."
        )
    scenes = split_scenes(narration)
    if len(scenes) < 2:
        raise ValueError("Use at least two narration lines to create separate AI-generated scenes.")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="almasawa-ai-") as temp:
        work = Path(temp)
        audio_files, video_files, audio_durations, word_timings = [], [], [], []
        for index, line in enumerate(scenes):
            audio = work / f"voice_{index:03d}.mp3"
            import asyncio
            boundaries = asyncio.run(synthesize_voice(line, audio))
            word_timings.append(boundaries)
            duration = probe_duration(audio)
            audio_files.append(audio)
            audio_durations.append(duration)
            generated = work / f"ai_scene_{index:03d}.mp4"
            generate_wan_clip(build_visual_prompt(topic, line, index + 1), generated)
            segment = work / f"segment_{index:03d}.mp4"
            run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(generated),
                "-t", f"{duration:.3f}", "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(segment)])
            video_files.append(segment)
        video_list, audio_list = work / "videos.txt", work / "audio.txt"
        video_list.write_text("".join(f"file '{p.as_posix()}'\\n" for p in video_files), encoding="utf-8")
        audio_list.write_text("".join(f"file '{p.as_posix()}'\\n" for p in audio_files), encoding="utf-8")
        silent_video, joined_audio = work / "joined.mp4", work / "narration.m4a"
        mastered_audio = work / "narration_mastered.m4a"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(video_list), "-c", "copy", str(silent_video)])
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(audio_list), "-c:a", "aac", "-b:a", "192k", str(joined_audio)])
        from engine.audio import master_narration
        master_narration(joined_audio, mastered_audio)
        subtitles = work / "captions.ass"
        write_subtitles(word_timings, audio_durations, subtitles)
        final = output / "abu-mohammed-tech.mp4"
        fonts_dir = "/usr/share/fonts/truetype/noto"
        run(["ffmpeg", "-y", "-i", str(silent_video), "-i", str(mastered_audio),
            "-vf", f"subtitles={subtitles.as_posix()}:fontsdir={fonts_dir}",
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", str(final)])
        if probe_duration(final) < 1:
            raise RuntimeError("Rendered MP4 failed duration validation.")
        (output / "ATTRIBUTION.txt").write_text(
            "All scenes are AI-generated with Wan2.2. No internet clips or stock footage used. "
            "Review model and weights license terms before publication.\\n", encoding="utf-8")
        report = {"topic": topic, "mode": "ai-generated-wan2.2",
            "visual_source_policy": "ai_generated_only", "external_video_sources": [],
            "scenes": len(scenes), "duration_seconds": round(probe_duration(final), 2),
            "resolution": "1080x1920", "fps": 30, "file": final.name}
        (output / "production-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return final


def load_narration(narration: str | None = None, narration_file: str | None = None) -> str:
    if narration_file:
        return Path(narration_file).read_text(encoding="utf-8-sig")
    if narration is None:
        raise ValueError("Provide narration text or --narration-file.")
    return narration


def main() -> None:
    """Backward-compatible entry point; the modular engine owns orchestration."""
    from engine.pipeline import main as engine_main
    engine_main()


if __name__ == "__main__":
    main()
