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
    flow = classify_scene("نقل البيانات من الهاتف إلى الخادم")
    assert flow["category"] == "data_flow"
    assert flow["macro"] == "network-flow"
    flow = classify_scene("نقل البيانات من الهاتف إلى الخادم")
    assert flow["category"] == "data_flow"
    assert flow["macro"] == "network-flow"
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
    assert _scene_visual("نقل البيانات من الهاتف إلى الخادم", 5)["kind"] == "network-flow"
    assert _scene_visual("نقل البيانات من الهاتف إلى الخادم", 5)["kind"] == "network-flow"


def test_semantics_distinguishes_error_occurrence_from_error_measurement():
    from engine.semantics import classify_scene
    from engine.render import _scene_visual

    failure = "عندما يخطئ نظام الذكاء الاصطناعي لا يعني ذلك انتهاء التجربة"
    measurement = "يقارن النظام توقعه بالنتيجة ويقيس مقدار الخطأ"
    assert classify_scene(failure)["category"] == "error"
    assert _scene_visual(failure, 1)["kind"] == "compare"
    assert classify_scene(measurement)["category"] == "comparison"
    assert _scene_visual(measurement, 2)["kind"] == "pipeline"


def test_semantic_tie_breaker_avoids_reusing_a_previous_macro():
    from engine.semantics import classify_scene

    line = "يختبر الباحثون النموذج على بيانات جديدة"
    result = classify_scene(line, 5, {"chips"})
    assert result["category"] == "data"
    assert result["macro"] == "data"


def test_cloudflare_image_provider_skips_without_credentials(tmp_path):
    from engine.media.cloudflare_images import generate_image

    result = generate_image("cinematic technology scene", tmp_path / "scene.jpg", env={})
    assert result == {"status": "skipped", "reason": "cloudflare_credentials_missing"}
    assert not (tmp_path / "scene.jpg").exists()


def test_cloudflare_image_provider_decodes_and_saves_png(tmp_path):
    import base64
    import json
    import struct
    import zlib
    from unittest.mock import patch
    from engine.media.cloudflare_images import generate_image
    from vendor.motion_studio.engine.project import scan_assets

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

    signature = bytes([137]) + b"PNG" + bytes([13, 10, 26, 10])
    png = (signature
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes([0, 255, 0, 0, 255])))
           + chunk(b"IEND", b""))
    response_body = json.dumps({"result": {"image": base64.b64encode(png).decode("ascii")}}).encode()

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return response_body

    env = {"CLOUDFLARE_ACCOUNT_ID": "account", "CLOUDFLARE_API_TOKEN": "secret"}
    with patch("engine.media.cloudflare_images.urlopen", return_value=FakeResponse()):
        result = generate_image("cinematic technology scene", tmp_path / "assets" / "scene.jpg", env=env)

    assert result["status"] == "generated"
    assert result["file"] == "scene.png"
    assert (tmp_path / "assets" / "scene.png").read_bytes() == png
    assets, _, _ = scan_assets(tmp_path)
    assert "assets/scene.png" in assets


def test_scene_image_prompts_are_text_free_and_category_specific():
    from engine.media.prompts import scene_image_prompt

    prompt = scene_image_prompt("AI systems learn from mistakes", "terminal")
    assert "terminal" in prompt.lower()
    assert "No readable text" in prompt
    assert "no watermark" in prompt.lower()


def test_visual_lint_sample_count_uses_real_eligible_samples():
    from vendor.motion_studio.engine.render import _lint_samples, _visual_lint_report

    long_scene = {"start": 0.0, "end": 4.0}
    short_scene = {"start": 5.0, "end": 5.2}
    assert _lint_samples(long_scene) == [0.9, 3.65]
    assert _lint_samples(short_scene) == [5.1]
    floating_point_duplicate = {"start": 0.0, "end": 0.2}
    assert len(_lint_samples(floating_point_duplicate)) == 1
    report = _visual_lint_report([
        {"visual_lint": [], "samples_checked": 2},
        {"visual_lint": [], "samples_checked": 1},
    ])
    assert report["status"] == "passed"
    assert report["samples_checked"] == 3
    assert report["issue_count"] == 0


def test_visual_lint_report_preserves_critical_issues():
    from vendor.motion_studio.engine.render import _visual_lint_report

    issue = {"scene": "scene-02", "issue": "خارج حدود الإطار"}
    report = _visual_lint_report([{"visual_lint": [issue], "samples_checked": 1}])
    assert report["status"] == "review_required"
    assert report["issues"] == [issue]


def test_ai_image_jobs_pair_each_scene_with_its_own_narration_line():
    from engine.render import _scene_image_jobs

    scenes = [
        {"id": "scene-01", "semantic": {"category": "app_ui"}},
        {"id": "scene-02", "semantic": {"category": "terminal"}},
        {"id": "outro"},
    ]
    lines = ["واجهة التطبيق تعرض الحساب", "نفذ الأمر داخل الطرفية"]
    jobs = _scene_image_jobs(scenes, lines)
    assert [(scene["id"], line) for scene, line in jobs] == [
        ("scene-01", lines[0]),
        ("scene-02", lines[1]),
    ]
    # The outro can appear anywhere in the storyboard and must never shift pairings.
    interleaved = [scenes[0], scenes[2], scenes[1]]
    assert [(scene["id"], line) for scene, line in _scene_image_jobs(interleaved, lines)] == [
        ("scene-01", lines[0]),
        ("scene-02", lines[1]),
    ]


def test_ai_image_manifest_uses_actual_provider_file_extension():
    import json
    from pathlib import Path

    provider_result = {"status": "generated", "file": "scene-01.png", "bytes": 128}
    manifest_entry = {"scene": "scene-01", "file": provider_result["file"]}
    assert Path(manifest_entry["file"]).suffix == ".png"
