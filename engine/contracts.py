"""Typed contracts shared by the production pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Scene:
    index: int
    narration: str
    estimated_seconds: float
    visual_query: str


@dataclass(frozen=True)
class ProductionConfig:
    topic: str
    narration: str
    mode: str
    output_dir: Path
    width: int = 1080
    height: int = 1920
    fps: int = 30
    voice: str = "ar-SA-HamedNeural"


@dataclass(frozen=True)
class QualityCheck:
    name: str
    passed: bool
    actual: str
    expected: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProductionResult:
    video: Path
    duration_seconds: float
    scene_count: int
    checks: tuple[QualityCheck, ...]
