from factory import ass_timestamp, license_is_commercially_usable, split_scenes


def test_split_scenes_ignores_blank_lines():
    assert split_scenes("المشهد الأول\n\nالمشهد الثاني  هنا") == [
        "المشهد الأول", "المشهد الثاني هنا"
    ]


def test_commercial_licenses_are_filtered():
    assert license_is_commercially_usable("CC BY 4.0")
    assert license_is_commercially_usable("CC0 1.0")
    assert license_is_commercially_usable("Public domain")
    assert not license_is_commercially_usable("CC BY-NC 4.0")
    assert not license_is_commercially_usable("CC BY-ND 4.0")
    assert not license_is_commercially_usable("")


def test_ass_timestamp_format():
    assert ass_timestamp(0) == "0:00:00.00"
    assert ass_timestamp(61.239) == "0:01:01.24"



def test_word_boundary_subtitles_are_written_with_real_timing():
    from factory import write_subtitles
    from pathlib import Path
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "captions.ass"
        write_subtitles(
            [[{"offset": 10_000_000, "duration": 5_000_000, "text": "مرحباً"}]],
            [2.0],
            target,
        )
        rendered = target.read_text(encoding="utf-8")
        assert "مرحباً" in rendered
        assert "0:00:01.00" in rendered



def test_narration_file_preserves_scene_line_breaks():
    from factory import load_narration, split_scenes
    from pathlib import Path
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        narration_file = Path(directory) / "narration.txt"
        narration_file.write_text("المشهد الأول\nالمشهد الثاني\nالمشهد الثالث", encoding="utf-8")
        narration = load_narration(narration_file=str(narration_file))
        assert len(split_scenes(narration)) == 3



def test_split_scenes_accepts_escaped_newline_sequences():
    from factory import split_scenes
    expected = ["المشهد الأول", "المشهد الثاني", "المشهد الثالث"]
    assert split_scenes(r"المشهد الأول\nالمشهد الثاني\nالمشهد الثالث") == expected
    assert split_scenes("المشهد الأول\nالمشهد الثاني\nالمشهد الثالث") == expected



def test_commons_search_uses_video_filter_and_english_fallbacks():
    from factory import commons_video_queries

    queries = commons_video_queries("الذكاء الاصطناعي", "يتعلم من الأخطاء")
    assert all(
        query.startswith("filetype:video ") or query.startswith("title:File:")
        for query in queries
    )
    assert "filetype:video data center" in queries
    assert "filetype:video artificial intelligence" in queries
    assert "title:File:2020-10-27 Datacenter switchback.webm" in queries
    assert "title:File:Sun-sunchronous orbit of AI data centers.webm" in queries
    assert len(queries) == len(set(queries))



def test_commons_ogg_mime_is_recognized_as_video():
    from factory import is_video_media

    assert is_video_media({"mime": "application/ogg", "url": "https://example.org/Computer.ogv"})
    assert is_video_media({"mediatype": "VIDEO", "mime": "application/octet-stream", "url": "https://example.org/clip.bin"})
    assert not is_video_media({"mime": "image/jpeg", "url": "https://example.org/photo.jpg"})
