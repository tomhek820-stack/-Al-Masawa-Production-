"""Runtime preflight checks; fail early with actionable diagnostics."""
from __future__ import annotations

import importlib.util
import shutil
import sys


def run_preflight() -> dict[str, str]:
    checks = {
        "python": sys.version.split()[0],
        "ffmpeg": shutil.which("ffmpeg") or "",
        "ffprobe": shutil.which("ffprobe") or "",
        "edge_tts": "available" if importlib.util.find_spec("edge_tts") else "",
        "requests": "available" if importlib.util.find_spec("requests") else "",
    }
    missing = [name for name, value in checks.items() if not value]
    if missing:
        raise RuntimeError("Production preflight failed; missing: " + ", ".join(missing))
    return checks
