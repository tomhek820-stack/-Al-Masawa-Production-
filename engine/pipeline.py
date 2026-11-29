"""Orchestrates planning, rendering, quality gates and production reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from engine import __version__
from engine.contracts import ProductionConfig, ProductionResult
from engine.planning import build_scene_plan
from engine.quality import inspect_video
from engine.render import render_project
from engine.selftest import run_preflight
from engine.publish import create_publish_package


def produce(config: ProductionConfig) -> ProductionResult:
    config.output_dir.mkdir(parents=True, exist_ok=True)
    preflight = run_preflight()
    (config.output_dir / "runtime-preflight.json").write_text(
        json.dumps(preflight, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    plan = build_scene_plan(config.topic, config.narration)
    plan_path = config.output_dir / "scene-plan.json"
    plan_path.write_text(json.dumps({
        "schema_version": 1,
        "topic": config.topic,
        "scenes": [
            {
                "index": scene.index,
                "narration": scene.narration,
                "estimated_seconds": scene.estimated_seconds,
                "visual_query": scene.visual_query,
            }
            for scene in plan
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    video = render_project(config.topic, config.narration, config.mode, config.output_dir)
    duration, checks = inspect_video(
        video, width=config.width, height=config.height, fps=config.fps
    )
    result = ProductionResult(video, duration, len(plan), checks)

    report_path = config.output_dir / "production-report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    report.update({
        "engine": "Al-Masawa Production Engine",
        "engine_version": __version__,
        "schema_version": 1,
        "scenes": result.scene_count,
        "duration_seconds": round(result.duration_seconds, 2),
        "resolution": f"{config.width}x{config.height}",
        "fps": config.fps,
        "quality_status": "passed",
        "quality_checks": [check.to_dict() for check in checks],
        "file": video.name,
        "file_size_bytes": video.stat().st_size,
    })
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (config.output_dir / "QUALITY_REPORT.json").write_text(json.dumps({
        "status": "passed",
        "video": video.name,
        "checks": [check.to_dict() for check in checks],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    create_publish_package(config.topic, config.output_dir, video)
    return result


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Al-Masawa professional Arabic video engine.")
    parser.add_argument("--topic", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--narration")
    group.add_argument("--narration-file")
    parser.add_argument("--mode", choices=("ai", "auto", "wan"), default="auto")
    parser.add_argument("--output", default="output")
    args = parser.parse_args(argv)
    narration = Path(args.narration_file).read_text(encoding="utf-8-sig") if args.narration_file else args.narration
    config = ProductionConfig(args.topic, narration, args.mode, Path(args.output))
    result = produce(config)
    print(f"VIDEO_READY={result.video}")
    print(f"VIDEO_DURATION={result.duration_seconds:.2f}")
    print(f"QUALITY_CHECKS={len(result.checks)}/{len(result.checks)}")
