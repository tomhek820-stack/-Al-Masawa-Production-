"""Strict media validation for finished video deliverables."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from engine.contracts import QualityCheck


def parse_fraction(value: str) -> float:
    try:
        numerator, denominator = value.split("/", 1)
        return float(numerator) / float(denominator)
    except (ValueError, ZeroDivisionError, AttributeError):
        return 0.0


def validate_probe_data(data: dict[str, Any], *, width: int = 1080,
                        height: int = 1920, fps: int = 30) -> tuple[QualityCheck, ...]:
    streams = data.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), {})
    audio = next((item for item in streams if item.get("codec_type") == "audio"), {})
    duration = float((data.get("format") or {}).get("duration") or 0)
    actual_fps = parse_fraction(str(video.get("avg_frame_rate", "0/0")))
    checks = (
        QualityCheck("video_stream", bool(video), str(video.get("codec_name", "missing")), "present"),
        QualityCheck("audio_stream", bool(audio), str(audio.get("codec_name", "missing")), "present"),
        QualityCheck("resolution", video.get("width") == width and video.get("height") == height,
                     f"{video.get('width', 0)}x{video.get('height', 0)}", f"{width}x{height}"),
        QualityCheck("frame_rate", abs(actual_fps - fps) <= 0.15,
                     f"{actual_fps:.3f} fps", f"{fps} fps ±0.15"),
        QualityCheck("video_codec", video.get("codec_name") == "h264",
                     str(video.get("codec_name", "missing")), "h264"),
        QualityCheck("audio_codec", audio.get("codec_name") == "aac",
                     str(audio.get("codec_name", "missing")), "aac"),
        QualityCheck("duration", duration >= 1.0, f"{duration:.2f}s", ">= 1.00s"),
    )
    return checks


def inspect_video(path: Path, *, width: int = 1080, height: int = 1920,
                  fps: int = 30) -> tuple[float, tuple[QualityCheck, ...]]:
    if not path.is_file() or path.stat().st_size < 4096:
        raise RuntimeError(f"Final video is missing or too small: {path}")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    duration = float((data.get("format") or {}).get("duration") or 0)
    checks = validate_probe_data(data, width=width, height=height, fps=fps)
    failed = [check for check in checks if not check.passed]
    if failed:
        detail = "; ".join(f"{item.name}: {item.actual} (expected {item.expected})" for item in failed)
        raise RuntimeError(f"Final video failed quality validation: {detail}")
    return duration, checks
