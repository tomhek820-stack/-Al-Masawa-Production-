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

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
VOICE = "ar-SA-HamedNeural"
USER_AGENT = "Al-Masawa-Production/0.1 (+https://github.com/tomhek820-stack/-Al-Masawa-Production-)"
COMMONS_SESSION = requests.Session()
COMMONS_SESSION.headers.update({"User-Agent": USER_AGENT})
COMMONS_RETRY = Retry(
    total=5, connect=3, read=3, status=5, backoff_factor=1.5,
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=frozenset({"GET"}), respect_retry_after_header=True,
)
COMMONS_SESSION.mount("https://", HTTPAdapter(max_retries=COMMONS_RETRY))
COMMONS_RESPONSE_CACHE: dict[str, list[dict]] = {}
ALLOWED_LICENSE_MARKERS = ("cc0", "cc by", "cc-by", "public domain", "publicdomain", "pd-")
BLOCKED_LICENSE_MARKERS = ("nc", "noncommercial", "nd", "noderivatives")


@dataclass
class Clip:
    path: Path
    title: str
    url: str
    author: str
    license_name: str
    license_url: str


def run(command: list[str], *, cwd: Path | None = None) -> None:
    subprocess.run(command, cwd=str(cwd) if cwd else None, check=True)


def probe_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def split_scenes(narration: str) -> list[str]:
    # Accept real line breaks and escaped line-break sequences from workflow inputs.
    normalized = narration.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\\n", "\n")
    return [
        re.sub(r"\s+", " ", line).strip()
        for line in normalized.splitlines()
        if line.strip()
    ]

def license_is_commercially_usable(name: str) -> bool:
    value = (name or "").strip().lower()
    if not value or any(marker in value for marker in BLOCKED_LICENSE_MARKERS):
        return False
    return any(marker in value for marker in ALLOWED_LICENSE_MARKERS)


def _metadata(info: dict, key: str) -> str:
    return str((info.get("extmetadata") or {}).get(key, {}).get("value", "")).strip()


def commons_video_queries(topic: str, scene: str) -> list[str]:
    # Arabic topic terms often have few Commons matches. Search broad English
    # equivalents and finish with two known, freely licensed technical clips.
    candidates = [
        f"filetype:video {topic} {scene}",
        f"filetype:video {topic}",
        "filetype:video artificial intelligence",
        "filetype:video machine learning",
        "filetype:video AI data center",
        "filetype:video data center",
        "filetype:video computer network",
        "filetype:video server room",
        "filetype:video technology",
        "title:File:2020-10-27 Datacenter switchback.webm",
        "title:File:Sun-sunchronous orbit of AI data centers.webm",
    ]
    unique: list[str] = []
    seen: set[str] = set()
    for query in candidates:
        normalized = " ".join(query.split())
        key = normalized.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(normalized)
    return unique


def is_video_media(info: dict) -> bool:
    mime = str(info.get("mime", "")).lower()
    media_type = str(info.get("mediatype", "")).upper()
    source = str(info.get("url", ""))
    extension = Path(source.split("?")[0]).suffix.lower()
    return (
        media_type == "VIDEO"
        or mime in {"video/mp4", "video/webm", "video/ogg", "application/ogg"}
        or extension in {".mp4", ".webm", ".ogv", ".ogg", ".mov", ".m4v"}
    )


def search_commons_video(query: str, workdir: Path, used: set[str]) -> Clip:
    if query.startswith("title:"):
        # A direct title lookup is a deterministic fallback if search ranking
        # does not surface a known compatible technical clip.
        params = {
            "action": "query", "format": "json", "titles": query[len("title:"):],
            "prop": "imageinfo", "iiprop": "url|mime|mediatype|size|extmetadata",
        }
    else:
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query if query.startswith("filetype:video ") else f"filetype:video {query}",
            "gsrnamespace": 6, "gsrlimit": 100,
            "prop": "imageinfo", "iiprop": "url|mime|mediatype|size|extmetadata",
        }
    if query in COMMONS_RESPONSE_CACHE:
        candidates = COMMONS_RESPONSE_CACHE[query]
    else:
        response = COMMONS_SESSION.get(COMMONS_API, params=params, timeout=(20, 90))
        response.raise_for_status()
        pages = (response.json().get("query") or {}).get("pages") or {}
        candidates = list(pages.values())  # Keep Commons relevance ranking.
        COMMONS_RESPONSE_CACHE[query] = candidates
    for page in candidates:
        info = (page.get("imageinfo") or [{}])[0]
        source = info.get("url", "")
        if not source or source in used or not is_video_media(info):
            continue
        try:
            if int(info.get("size", 0) or 0) > 180 * 1024 * 1024:
                continue
        except (TypeError, ValueError):
            pass
        license_name = _metadata(info, "LicenseShortName") or _metadata(info, "UsageTerms")
        if not license_is_commercially_usable(license_name):
            continue
        author = _metadata(info, "Artist") or "Unknown author"
        license_url = _metadata(info, "LicenseUrl")
        title = page.get("title", "Untitled Commons video")
        destination = workdir / f"source_{len(used):03d}{Path(source.split('?')[0]).suffix or '.video'}"
        try:
            with COMMONS_SESSION.get(source, stream=True, timeout=(30, 180)) as media:
                media.raise_for_status()
                length = int(media.headers.get("Content-Length", "0") or 0)
                if length > 180 * 1024 * 1024:
                    continue
                written = 0
                with destination.open("wb") as handle:
                    for chunk in media.iter_content(1024 * 1024):
                        if not chunk:
                            continue
                        written += len(chunk)
                        if written > 180 * 1024 * 1024:
                            raise ValueError("Source clip exceeds 180 MiB limit")
                        handle.write(chunk)
            if destination.stat().st_size < 4096:
                destination.unlink(missing_ok=True)
                continue
            run(["ffprobe", "-v", "error", "-i", str(destination)])
        except Exception:
            destination.unlink(missing_ok=True)
            continue
        used.add(source)
        return Clip(destination, title, source, author, license_name, license_url)
    raise RuntimeError(f"No usable, commercially compatible video found on Wikimedia Commons for: {query}")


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
    scenes = split_scenes(narration)
    if not scenes:
        raise ValueError("Narration is empty. Add one or more lines of Arabic narration.")
    if len(scenes) < 2:
        raise ValueError("Use at least two narration lines so the video can be divided into scenes.")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="almasawa-") as temp:
        work = Path(temp)
        audio_files: list[Path] = []
        video_files: list[Path] = []
        audio_durations: list[float] = []
        word_timings: list[list[dict]] = []
        attributions: list[str] = []
        use_wan = mode == "wan" or (mode == "auto" and gpu_wan_ready())
        if mode == "wan" and not gpu_wan_ready():
            raise RuntimeError("WAN mode requested, but no prepared Wan2.2 runner with >=24GB VRAM is available.")
        used_sources: set[str] = set()
        for index, line in enumerate(scenes):
            audio = work / f"voice_{index:03d}.mp3"
            import asyncio
            boundaries = asyncio.run(synthesize_voice(line, audio))
            word_timings.append(boundaries)
            duration = probe_duration(audio)
            audio_files.append(audio)
            audio_durations.append(duration)
            if use_wan:
                clip_path = work / f"wan_{index:03d}.mp4"
                generate_wan_clip(line, clip_path)
                clip = Clip(clip_path, "Wan2.2 generated scene", "https://github.com/Wan-Video/Wan2.2",
                            "AI-generated", "Wan2.2 Apache-2.0 code; model terms apply", "")
            else:
                clip = None
                last_error: RuntimeError | None = None
                for query in commons_video_queries(topic, line):
                    try:
                        clip = search_commons_video(query, work, used_sources)
                        break
                    except RuntimeError as error:
                        last_error = error
                if clip is None:
                    raise RuntimeError(
                        f"No commercially reusable Commons video found after "
                        f"{len(commons_video_queries(topic, line))} focused and fallback searches."
                    ) from last_error
                attributions.append(
                    f"- {clip.title}\n  Author: {clip.author}\n  License: {clip.license_name}\n"
                    f"  License URL: {clip.license_url or 'Not supplied'}\n  Source: {clip.url}"
                )
            segment = work / f"segment_{index:03d}.mp4"
            run([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(clip.path),
                "-t", f"{duration:.3f}", "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(segment),
            ])
            video_files.append(segment)
        video_list = work / "videos.txt"
        video_list.write_text("".join(f"file '{p.as_posix()}'\n" for p in video_files), encoding="utf-8")
        audio_list = work / "audio.txt"
        audio_list.write_text("".join(f"file '{p.as_posix()}'\n" for p in audio_files), encoding="utf-8")
        silent_video = work / "joined.mp4"
        joined_audio = work / "narration.m4a"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(video_list),
             "-c", "copy", str(silent_video)])
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(audio_list),
             "-c:a", "aac", "-b:a", "192k", str(joined_audio)])
        subtitles = work / "captions.ass"
        write_subtitles(word_timings, audio_durations, subtitles)
        final = output / "abu-mohammed-tech.mp4"
        fonts_dir = "/usr/share/fonts/truetype/noto"
        run([
            "ffmpeg", "-y", "-i", str(silent_video), "-i", str(joined_audio),
            "-vf", f"subtitles={subtitles.as_posix()}:fontsdir={fonts_dir}",
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(final),
        ])
        if probe_duration(final) < 1:
            raise RuntimeError("Rendered MP4 failed duration validation.")
        if attributions:
            (output / "ATTRIBUTION.txt").write_text(
                "Media attribution — review before commercial publication\n\n" +
                "\n\n".join(attributions) + "\n", encoding="utf-8"
            )
        else:
            (output / "ATTRIBUTION.txt").write_text(
                "Wan2.2-generated scenes. No external stock footage used. "
                "Review Wan2.2 code and model license terms before publication.\n",
                encoding="utf-8"
            )
        report = {
            "topic": topic, "mode": "wan2.2" if use_wan else "wikimedia-commons",
            "scenes": len(scenes), "duration_seconds": round(probe_duration(final), 2),
            "resolution": "1080x1920", "fps": 30, "file": final.name,
        }
        (output / "production-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return final


def load_narration(narration: str | None = None, narration_file: str | None = None) -> str:
    if narration_file:
        return Path(narration_file).read_text(encoding="utf-8-sig")
    if narration is None:
        raise ValueError("Provide narration text or --narration-file.")
    return narration


def main() -> None:
    parser = argparse.ArgumentParser(description="Produce an Arabic vertical short video.")
    parser.add_argument("--topic", required=True)
    narration_group = parser.add_mutually_exclusive_group(required=True)
    narration_group.add_argument("--narration")
    narration_group.add_argument("--narration-file")
    parser.add_argument("--mode", choices=("auto", "commons", "wan"), default="auto")
    parser.add_argument("--output", default="output")
    args = parser.parse_args()
    narration = load_narration(args.narration, args.narration_file)
    result = render_video(args.topic, narration, args.mode, Path(args.output))
    print(f"VIDEO_READY={result}")
    print(f"VIDEO_DURATION={probe_duration(result):.2f}")


if __name__ == "__main__":
    main()
