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
