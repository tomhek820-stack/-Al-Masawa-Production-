"""Storyboard-driven motion renderer based on the MIT Motion Studio runtime.

This backend creates original animated vector/UI scenes locally with Chromium+FFmpeg.
It never downloads or inserts third-party video footage. It is a motion-graphics
alternative, not a claim of photorealistic AI video generation.
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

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


def _scene_visual(line: str, index: int) -> dict:
    """Choose a distinct visual grammar from the meaning of each narration line."""
    s = line.lower()
    if any(word in s for word in ("يقارن", "مقارنة", "بدلاً من", "بدلا من", "على عكس", "الفرق بين", "توقع", "النتيجة", "يقيس")):
        return {
            "kind": "pipeline",
            "items": [
                {"text": "توقع النموذج", "icon": "chip"},
                {"text": "النتيجة الحقيقية", "icon": "chart"},
                {"text": "قياس الفرق", "icon": "search"},
            ],
        }
    if any(word in s for word in ("يخطئ", "خطأ", "فشل", "خطر", "تحذير")):
        return {
            "kind": "compare",
            "bad": {"icon": "x", "text": "خطأ بلا مراجعة"},
            "good": {"icon": "check", "text": "تعلّم من النتيجة"},
            "strikeAt": "S+1.1",
        }
    if any(word in s for word in ("منحاز", "خاطئة", "خصوصية")):
        return {
            "kind": "steps",
            "items": [
                {"text": "فحص البيانات"},
                {"text": "كشف الانحياز"},
                {"text": "اختبار مستقل"},
            ],
            "stagger": 0.65,
        }
    if any(word in s for word in ("أمثلة", "بيانات", "تدريب", "النموذج")):
        return {
            "kind": "chips",
            "items": [
                {"text": "أمثلة متنوعة", "icon": "folder"},
                {"text": "تعديل النموذج", "icon": "gear"},
                {"text": "تحسين القرار", "icon": "chart"},
            ],
        }
    if any(word in s for word in ("شبكة", "اتصال", "إنترنت", "انترنت")):
        return {"kind": "orbit", "items": ["globe", "wifi", "cloud", "shield"]}
    if any(word in s for word in ("خطوات", "أولاً", "ثانياً", "بعدها")):
        return {
            "kind": "steps",
            "items": [{"text": "ابدأ"}, {"text": "نفّذ"}, {"text": "تحقّق"}],
        }
    return {
        "kind": "orbit",
        "items": ["chip", "code", "chart", "shield"],
        "radius": 300,
    }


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
        for index, line in enumerate(lines, start=1):
            scene = {
                "id": f"scene-{index:02d}",
                "lines": [index],
                "headline": _headline(line, 5),
                "accent": ["c1", "c2", "c3", "c4"][(index - 1) % 4],
            }
            scene.update(_scene_visual(line, index))
            if scene["kind"] == "big-text":
                scene.update({"icon": _icon(line), "text": _headline(line, 4)})
            scenes.append(scene)
        # Preserve the final narrated scene, then append a separate branded outro
        # during the trailing silence reserved by _make_voice.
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
        (output_dir / "ATTRIBUTION.txt").write_text(
            "Visuals: original vector/UI motion graphics rendered locally by the vendored MIT Motion Studio runtime. "
            "No internet video clips, stock footage, Wikimedia media or downloaded visual assets were used.\n"
            "This output is motion graphics, not photorealistic AI-generated live-action footage.\n",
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
            "file": final.name,
        }
        (output_dir / "production-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return final
