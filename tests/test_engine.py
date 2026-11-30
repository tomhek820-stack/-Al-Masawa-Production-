import pytest

from engine.planning import build_scene_plan, split_narration
from engine.quality import parse_fraction, validate_probe_data


def test_scene_planner_creates_structured_scenes():
    scenes = build_scene_plan("الذكاء الاصطناعي", "المشهد الأول يشرح الفكرة.\nالمشهد الثاني يعرض النتيجة.")
    assert len(scenes) == 2
    assert scenes[0].index == 1
    assert scenes[0].estimated_seconds > 0
    assert "الذكاء الاصطناعي" in scenes[0].visual_query


def test_scene_splitter_accepts_escaped_newlines():
    assert split_narration(r"الأول\nالثاني") == ["الأول", "الثاني"]


def test_planner_rejects_single_scene():
    with pytest.raises(ValueError):
        build_scene_plan("موضوع", "مشهد واحد فقط")


def test_parse_fraction_handles_invalid_values():
    assert parse_fraction("30000/1001") == pytest.approx(30000 / 1001)
    assert parse_fraction("0/0") == 0
    assert parse_fraction("invalid") == 0


def test_quality_gate_checks_video_audio_portrait_and_codecs():
    data = {
        "streams": [
            {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920,
             "avg_frame_rate": "30/1"},
            {"codec_type": "audio", "codec_name": "aac"},
        ],
        "format": {"duration": "52.4"},
    }
    checks = validate_probe_data(data)
    assert all(check.passed for check in checks)
    assert len(checks) == 7


def test_quality_gate_rejects_missing_audio():
    data = {
        "streams": [{"codec_type": "video", "codec_name": "h264", "width": 1080,
                     "height": 1920, "avg_frame_rate": "30/1"}],
        "format": {"duration": "10"},
    }
    checks = validate_probe_data(data)
    assert not next(check for check in checks if check.name == "audio_stream").passed


def test_publish_package_is_generated_without_auto_posting(tmp_path):
    import json
    from engine.publish import create_publish_package

    video = tmp_path / "sample.mp4"
    video.write_bytes(b"video")
    (tmp_path / "ATTRIBUTION.txt").write_text("Source license record", encoding="utf-8")
    package_path, description_path = create_publish_package("الذكاء الاصطناعي يتعلم", tmp_path, video)
    package = json.loads(package_path.read_text(encoding="utf-8"))
    assert package["channel"] == "أبو محمد تك"
    assert package["video_exists"] is True
    assert package["auto_published"] is False
    assert "ATTRIBUTION.txt" in description_path.read_text(encoding="utf-8")

def test_motion_renderer_splits_script_and_selects_relevant_visual_icons():
    from engine.render import _icon, _lines

    assert _lines("الجملة الأولى.\\nالجملة الثانية.") == ["الجملة الأولى.", "الجملة الثانية."]
    assert _icon("يتعلم الذكاء الاصطناعي من البيانات") == "chip"
    assert _icon("افتح تطبيق الهاتف") == "phone"


def test_motion_renderer_rejects_stock_video_modes(tmp_path):
    from engine.render import render_project

    with pytest.raises(ValueError, match="motion"):
        render_project("موضوع", "السطر الأول\\nالسطر الثاني", "commons", tmp_path)


def test_motion_renderer_selects_varied_storytelling_layouts():
    from engine.render import _scene_visual

    assert _scene_visual("عندما يخطئ النظام لا تنتهي التجربة", 1)["kind"] == "compare"
    assert _scene_visual("يقارن النظام بين توقعه والنتيجة", 2)["kind"] == "pipeline"
    assert _scene_visual("تستخدم أمثلة كثيرة لتعديل النموذج", 3)["kind"] == "chips"
    assert _scene_visual("قد يتعلم أنماطاً خاطئة بسبب البيانات المنحازة", 4)["kind"] == "steps"


def test_outro_is_scheduled_after_final_narration_without_replacing_scene():
    from engine.render import _outro_scene

    outro = _outro_scene(line_count=5, final_line_duration=4.2)
    assert outro["id"] == "outro"
    assert outro["lines"] == [5]
    assert outro["pre"] == pytest.approx(-4.75)
    assert outro["kind"] == "outro"
    assert outro["headline"] is False


def test_semantic_classifier_routes_technical_content_by_weighted_meaning():
    from engine.semantics import classify_scene

    assert classify_scene("افتح واجهة التطبيق واضغط زر الدخول")["category"] == "app_ui"
    assert classify_scene("اكتب أمر في الطرفية لتشغيل كود Python")["category"] == "terminal"
    assert classify_scene("يعرض الرسم البياني نسبة الدقة ومعدل التحسن")["category"] == "data"
    assert classify_scene("افحص الهاتف والمعالج والبطارية")["category"] == "device"
    assert classify_scene("البيانات المنحازة قد تنتج قرارات خاطئة")["category"] == "bias"


def test_semantic_classifier_exposes_evidence_and_fallback():
    from engine.semantics import classify_scene

    result = classify_scene("واجهة التطبيق تعرض لوحة التحكم")
    assert result["macro"] == "app-ui"
    assert "واجهة التطبيق" in result["evidence"]
    fallback = classify_scene("حكاية عن فكرة جديدة")
    assert fallback["category"] == "concept"
    assert fallback["reason"] == "no_dictionary_evidence"


def test_semantic_scene_visuals_select_specialized_macros():
    from engine.render import _scene_visual

    assert _scene_visual("افتح واجهة التطبيق واضغط زر الدخول", 1)["kind"] == "app-ui"
    assert _scene_visual("اكتب أمر في الطرفية لتشغيل كود Python", 2)["kind"] == "terminal"
    assert _scene_visual("افحص الهاتف والمعالج والبطارية", 3)["kind"] == "device"
    assert _scene_visual("يعرض الرسم البياني نسبة الدقة ومعدل التحسن", 4)["kind"] == "data"


def test_semantic_classifier_normalizes_diacritics_and_avoids_duplicate_substring_scores():
    from engine.semantics import classify_scene

    result = classify_scene("اِفْتَحْ واجهةَ التطبيق")
    assert result["category"] == "app_ui"
    # The specific phrase wins without also double-counting the generic word "تطبيق".
    assert result["evidence"].count("واجهة التطبيق") == 1


def test_semantic_classifier_uses_previous_category_to_break_ties():
    from engine.semantics import classify_scene

    first = classify_scene("خطوات حماية البيانات", index=0)
    second = classify_scene("خطوات حماية البيانات", index=0, previous=first["category"])
    assert first["category"] != second["category"]


def test_semantic_scene_visuals_attach_auditable_semantic_metadata():
    from engine.render import _scene_visual
    from engine.semantics import classify_scene

    meaning = classify_scene("افتح واجهة التطبيق")
    visual = _scene_visual("افتح واجهة التطبيق", 1, meaning)
    assert visual["kind"] == "app-ui"
    assert visual["semantic"]["category"] == "app_ui"
    assert visual["semantic"]["evidence"]
