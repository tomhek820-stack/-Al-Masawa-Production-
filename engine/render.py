"""Storyboard-driven motion renderer based on the MIT Motion Studio runtime.

This backend creates original animated vector/UI scenes locally with Chromium+FFmpeg.
It never downloads or inserts third-party video footage. It is a motion-graphics
alternative, not a claim of photorealistic AI video generation.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from engine.semantics import classify_scene
from vendor.motion_studio.engine.render import render as render_storyboard


def _lines(narration: str) -> list[str]:
    normalized = narration.replace("\r\n", "\n").replace("\r", "\n").replace("\\n", "\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in normalized.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("يحتاج محرك الموشن إلى سطرين على الأقل لتكوين مشاهد مترابطة.")
    return lines


def _icon(line: str) -> str:
    s = line.lower()
    choices = [
        (("هاتف", "جوال", "تطبيق", "اندرويد"), "phone"),
        (("ذكاء", "تعلم", "نموذج", "بيانات"), "chip"),
        (("كود", "برمج", "شفرة", "مطور"), "code"),
        (("خطأ", "مشكلة", "فشل", "تحذير"), "shield"),
        (("حماية", "أمان", "خصوص", "كلمة مرور"), "lock"),
        (("شبكة", "انترنت", "اتصال"), "globe"),
        (("صوت", "تحدث", "تعليق"), "mic"),
        (("مال", "ربح", "سعر"), "money"),
        (("وقت", "سرعة"), "clock"),
        (("ملف", "مجلد"), "folder"),
        (("فيديو", "مشهد", "كاميرا"), "camera"),
        (("صورة", "تصميم"), "image"),
    ]
    for words, icon in choices:
        if any(word in s for word in words):
            return icon
    return "spark"


def _headline(line: str, limit: int = 5) -> str:
    words = re.sub(r"[،؛:!?؟…]", " ", line).split()
    return " ".join(words[:limit]) or "الفكرة ببساطة"


async def _make_voice(lines: list[str], work: Path) -> tuple[Path, list[list[float]]]:
    from factory import synthesize_voice

    clips: list[Path] = []
    durations: list[float] = []
    for index, line in enumerate(lines):
        clip = work / f"voice_{index:03d}.mp3"
        await synthesize_voice(line, clip)
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(clip)],
            check=True, capture_output=True, text=True,
        )
        durations.append(float(probe.stdout.strip()))
        clips.append(clip)

    audio = work / "voice.mp3"
    args = ["ffmpeg", "-y"]
    filters = []
    concat_inputs = []
    input_index = 0
    for i, clip in enumerate(clips):
        args += ["-i", str(clip)]
        filters.append(f"[{input_index}:a]aresample=24000,aformat=channel_layouts=mono[a{input_index}]")
        concat_inputs.append(f"[a{input_index}]")
        input_index += 1
        # Keep normal sentence pauses short, but reserve a clean visual outro after the final line.
        pause = 3.0 if i == len(clips) - 1 else 0.55
        args += ["-f", "lavfi", "-t", str(pause), "-i", "anullsrc=r=24000:cl=mono"]
        filters.append(f"[{input_index}:a]aresample=24000,aformat=channel_layouts=mono[s{input_index}]")
        concat_inputs.append(f"[s{input_index}]")
        input_index += 1
    filters.append("".join(concat_inputs) + f"concat=n={len(concat_inputs)}:v=0:a=1[out]")
    args += ["-filter_complex", ";".join(filters), "-map", "[out]", "-c:a", "libmp3lame",
             "-b:a", "96k", str(audio)]
    subprocess.run(args, check=True, capture_output=True, text=True)

    timing = []
    cursor = 0.0
    for duration in durations:
        timing.append([round(cursor, 3), round(cursor + duration, 3)])
        cursor += duration + 0.55
    return audio, timing


def _scene_visual(line: str, index: int, semantic: dict | None = None) -> dict:
    """Map explainable semantic evidence to a specialized visual macro."""
    meaning = semantic or classify_scene(line, index)
    category = meaning["category"]
    base = {"semantic": meaning}
    if category == "comparison":
        return {**base, "kind": "pipeline", "items": [
            {"text": "توقع النظام", "icon": "chip"}, {"text": "النتيجة الفعلية", "icon": "chart"},
            {"text": "قياس الفرق", "icon": "search"}]}
    if category == "error":
        return {**base, "kind": "compare", "bad": {"icon": "x", "text": "خطأ بلا مراجعة"},
                "good": {"icon": "check", "text": "تعلّم من النتيجة"}, "strikeAt": "S+1.1"}
    if category == "bias":
        return {**base, "kind": "steps", "items": [
            {"text": "فحص مصادر البيانات"}, {"text": "كشف الانحياز"}, {"text": "اختبار مستقل"}], "stagger": .65}
    if category == "app_ui":
        return {**base, "kind": "app-ui", "appTitle": "واجهة التطبيق", "primary": "الخدمة تعمل",
                "items": [{"text": "لوحة التحكم", "icon": "chart"}, {"text": "الإعدادات", "icon": "gear"},
                          {"text": "الحساب", "icon": "person"}]}
    if category == "terminal":
        return {**base, "kind": "terminal", "lines": [
            {"t": "$ zoro --inspect", "color": "c2"}, {"t": "جاري تحليل الأمر..."},
            {"t": "تم التحقق من المدخلات", "color": "c2"}, {"t": "STATUS: READY", "color": "c3"}]}
    if category == "device":
        return {**base, "kind": "device", "deviceTitle": "مكوّن الجهاز", "icon": _icon(line)}
    if category == "data":
        return {**base, "kind": "data", "value": 87, "items": [
            {"label": "المدخلات", "value": .84, "color": "c1"}, {"label": "الدقة", "value": .72, "color": "c2"},
            {"label": "التحسن", "value": .93, "color": "c3"}]}
    if category == "security":
        return {**base, "kind": "steps", "items": [
            {"text": "تحقق من الهوية"}, {"text": "احمِ البيانات"}, {"text": "راجع الصلاحيات"}], "stagger": .6}
    if category == "workflow":
        return {**base, "kind": "steps", "items": [{"text": "ابدأ"}, {"text": "نفّذ"}, {"text": "تحقّق"}]}
    if category == "data_flow":
        return {**base, "kind": "network-flow", "items": [
            {"text": "مصدر البيانات", "icon": "database", "color": "c1"},
            {"text": "الخادم", "icon": "server", "color": "c2"},
            {"text": "المعالجة", "icon": "cpu", "color": "c3"},
            {"text": "النتيجة", "icon": "check-circle", "color": "c2"}]}
    if category == "network":
        return {**base, "kind": "network-flow", "items": [
            {"text": "الجهاز", "icon": "smartphone", "color": "c1"},
            {"text": "الشبكة", "icon": "wifi", "color": "c2"},
            {"text": "الخادم", "icon": "server", "color": "c3"},
            {"text": "الاستجابة", "icon": "check-circle", "color": "c2"}]}
    if category == "ai_model":
        return {**base, "kind": "chips", "items": [
            {"text": "بيانات التدريب", "icon": "folder"}, {"text": "تحليل الأنماط", "icon": "chip"},
            {"text": "تحسين النموذج", "icon": "chart"}]}
    return {**base, "kind": "orbit", "items": ["chip", "code", "chart", "shield"], "radius": 300}


def _scene_image_jobs(scenes: list[dict], narration_lines: list[str]) -> list[tuple[dict, str]]:
    """Pair each narrated scene with its own line; never reuse a stale loop variable."""
    narrated_scenes = [scene for scene in scenes if scene.get("id") != "outro"]
    if len(narrated_scenes) != len(narration_lines):
        raise ValueError(
            f"Scene/narration mismatch: {len(narrated_scenes)} scenes for {len(narration_lines)} lines"
        )
    return list(zip(narrated_scenes, narration_lines))


def _outro_scene(line_count: int, final_line_duration: float) -> dict:
    """Schedule branding after the final spoken line, not on top of its visual."""
    return {
        "id": "outro",
        "lines": [line_count],
        "pre": -(final_line_duration + 0.55),
        "kind": "outro",
        "title": "أبو محمد تك",
        "subtitle": "تابعنا للمزيد من التقنية والذكاء الاصطناعي",
        "headline": False,
    }


def render_project(topic: str, narration: str, mode: str, output_dir: Path) -> Path:
    if mode not in {"motion", "auto"}:
        raise ValueError("المحرك الحالي يعمل بوضع motion فقط؛ لا توجد لقطات إنترنت أو fallback إلى Wan2.2.")
    lines = _lines(narration)
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="almasawa-motion-") as temp:
        work = Path(temp)
        project = work / "project"
        project.mkdir()
        (project / "script.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        audio, timing = asyncio.run(_make_voice(lines, work))
        shutil.copy2(audio, project / "voice.mp3")

        scenes = []
        used_visuals = set()
        for index, line in enumerate(lines, start=1):
            scene = {
                "id": f"scene-{index:02d}",
                "lines": [index],
                "headline": _headline(line, 5),
                "accent": ["c1", "c2", "c3", "c4"][(index - 1) % 4],
            }
            meaning = classify_scene(line, index, used_visuals)
            scene.update(_scene_visual(line, index, meaning))
            used_visuals.update({meaning["category"], meaning["macro"]})
            if scene["kind"] == "big-text":
                scene.update({"icon": _icon(line), "text": _headline(line, 4)})
            scenes.append(scene)
        media_manifest = {
            "enabled": os.environ.get("ALMASAWA_AI_IMAGES", "0") == "1",
            "provider": "cloudflare-workers-ai",
            "model": os.environ.get("CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell"),
            "generated": [],
            "skipped": [],
            "failed": [],
        }
        if media_manifest["enabled"]:
            from engine.media.cloudflare_images import credentials_available, generate_image
            from engine.media.prompts import scene_image_prompt

            if not credentials_available():
                media_manifest["skipped"].append({"reason": "cloudflare_credentials_missing"})
            else:
                assets_dir = project / "assets"
                assets_dir.mkdir(parents=True, exist_ok=True)
                try:
                    image_limit = max(0, min(10, int(os.environ.get("ALMASAWA_AI_IMAGES_MAX", "5"))))
                except ValueError:
                    image_limit = 5
                generated_count = 0
                for scene, narration_line in _scene_image_jobs(scenes, lines):
                    if generated_count >= image_limit:
                        media_manifest["skipped"].append({"scene": scene["id"], "reason": "per_run_image_limit"})
                        continue
                    meaning = scene.get("semantic", {})
                    prompt = scene_image_prompt(topic, meaning.get("category", "concept"), narration_line)
                    filename = f"{scene['id']}.jpg"
                    try:
                        result_image = generate_image(prompt, assets_dir / filename)
                        if result_image.get("status") == "generated":
                            scene["art"] = f"assets/{result_image['file']}"
                            scene["art_zoom"] = True
                            media_manifest["generated"].append({
                                "scene": scene["id"], "file": result_image["file"],
                                "provider": result_image["provider"], "model": result_image["model"],
                                "license": result_image["license"], "bytes": result_image["bytes"],
                            })
                            generated_count += 1
                        else:
                            media_manifest["skipped"].append({"scene": scene["id"], "reason": result_image.get("reason")})
                    except Exception as exc:
                        media_manifest["failed"].append({"scene": scene["id"], "error": str(exc)[:300]})
                        # Quota and authentication failures usually affect all following requests.
                        if "HTTP 401" in str(exc) or "HTTP 403" in str(exc) or "HTTP 429" in str(exc):
                            break
        scenes.append(_outro_scene(len(lines), timing[-1][1] - timing[-1][0]))

        storyboard = {
            "duration": round(timing[-1][1] + 3.0, 3),
            "meta": {"title": topic, "format": "9:16", "theme": "midnight", "lang": "ar", "fps": 30},
            "audio": "voice.mp3",
            "script": "script.txt",
            "timing": timing,
            "captions": {"mode": "karaoke"},
            "scenes": scenes,
        }
        (project / "media-manifest.json").write_text(
            json.dumps(media_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (project / "storyboard.json").write_text(
            json.dumps(storyboard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        result = render_storyboard(project, out=project / "build" / "video.mp4", workers=1)
        rendered = Path(result["video"])
        if not rendered.is_file() or rendered.stat().st_size < 100_000:
            raise RuntimeError("محرك Chromium لم ينتج ملف فيديو صالحاً.")
        final = output_dir / "abu-mohammed-tech.mp4"
        shutil.copy2(rendered, final)
        shutil.copy2(project / "storyboard.json", output_dir / "storyboard.json")
        shutil.copy2(project / "media-manifest.json", output_dir / "media-manifest.json")
        lint_path = project / "build" / "visual-lint.json"
        if lint_path.is_file():
            shutil.copy2(lint_path, output_dir / "visual-lint.json")
        visual_note = (
            "original vector/UI motion graphics rendered locally by the vendored MIT Motion Studio runtime"
            if not media_manifest["generated"] else
            "original vector/UI motion graphics plus AI-generated images via Cloudflare Workers AI / FLUX.1 schnell (Apache-2.0 model license)"
        )
        (output_dir / "ATTRIBUTION.txt").write_text(
            "Visuals: " + visual_note + "\n"
            "No stock footage or third-party video clips were used.\n"
            "AI-generated still images, when enabled, are animated locally; this is not AI-generated live-action video.\n",
            encoding="utf-8",
        )
        report = {
            "topic": topic,
            "mode": "storyboard-motion-graphics",
            "visual_source_policy": "original_generated_motion_graphics_only",
            "external_video_sources": [],
            "scenes": len(scenes),
            "duration_seconds": result["duration"],
            "resolution": "1080x1920",
            "fps": 30,
            "renderer": "Chromium deterministic timeline + FFmpeg",
            "semantic_scene_plan": [scene.get("semantic", {}) for scene in scenes if scene.get("id") != "outro"],
            "visual_lint": "passed" if json.loads((output_dir / "visual-lint.json").read_text(encoding="utf-8")).get("status") == "passed" else "review_required",
            "media_generation": media_manifest,
            "visual_source_policy": "motion_graphics_plus_optional_ai_stills" if media_manifest["generated"] else "original_generated_motion_graphics_only",
            "file": final.name,
        }
        (output_dir / "production-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return final
