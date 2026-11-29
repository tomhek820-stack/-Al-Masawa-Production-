"""Deterministic scene planning before media generation."""
from __future__ import annotations

import re

from engine.contracts import Scene


def split_narration(narration: str) -> list[str]:
    normalized = narration.replace("\\r\\n", "\\n").replace("\\r", "\\n")
    normalized = normalized.replace("\\\\n", "\\n")
    return [
        re.sub(r"\\s+", " ", line).strip()
        for line in normalized.splitlines()
        if line.strip()
    ]


def build_scene_plan(topic: str, narration: str) -> list[Scene]:
    lines = split_narration(narration)
    if len(lines) < 2:
        raise ValueError("A professional short needs at least two separate narration scenes.")
    plan: list[Scene] = []
    for index, line in enumerate(lines, start=1):
        words = len(line.split())
        # Planning estimate only; final timing is taken from the generated voice track.
        estimate = max(2.0, words / 2.45)
        query = " ".join(part for part in (topic.strip(), line[:180].strip()) if part)
        plan.append(Scene(index, line, round(estimate, 2), query))
    return plan
