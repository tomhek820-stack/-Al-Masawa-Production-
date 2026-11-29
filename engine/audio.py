"""Audio mastering helpers for consistent Arabic narration."""
from __future__ import annotations

import subprocess
from pathlib import Path


def master_narration(source: Path, destination: Path) -> Path:
    if not source.is_file() or source.stat().st_size < 1024:
        raise RuntimeError(f"Narration audio is missing or invalid: {source}")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(source),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        str(destination),
    ], check=True, capture_output=True, text=True)
    if not destination.is_file() or destination.stat().st_size < 1024:
        raise RuntimeError("Audio mastering did not produce a valid output.")
    return destination
