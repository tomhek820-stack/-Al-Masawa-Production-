"""Runtime preflight checks; fail early with actionable diagnostics."""
from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path


def run_preflight() -> dict[str, str]:
    checks = {
        "python": sys.version.split()[0],
        "ffmpeg": shutil.which("ffmpeg") or "",
        "ffprobe": shutil.which("ffprobe") or "",
        "edge_tts": "available" if importlib.util.find_spec("edge_tts") else "",
        "requests": "available" if importlib.util.find_spec("requests") else "",
        "playwright": "available" if importlib.util.find_spec("playwright") else "",
    }
    runtime = Path(__file__).resolve().parent.parent / "vendor" / "motion_studio" / "runtime" / "index.html"
    checks["motion_runtime"] = str(runtime) if runtime.is_file() else ""
    missing = [name for name, value in checks.items() if not value]
    if missing:
        raise RuntimeError("Production preflight failed; missing: " + ", ".join(missing))
    return checks
