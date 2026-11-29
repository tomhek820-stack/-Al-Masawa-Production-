"""Rendering adapter separating studio orchestration from render backends."""
from __future__ import annotations

from pathlib import Path


def render_project(topic: str, narration: str, mode: str, output_dir: Path) -> Path:
    # Backend selection remains centralized in the proven factory renderer:
    # Wan2.2 when explicitly requested/available, otherwise licensed Commons video.
    from factory import render_video
    return render_video(topic, narration, mode, output_dir)
