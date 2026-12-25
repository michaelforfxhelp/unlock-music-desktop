from unlock_music_desktop.formats.capabilities import protected_format_status


def test_protected_format_status_contains_major_formats():
    rows = protected_format_status()
    names = {row["format"] for row in rows}

    assert "酷狗音乐" in names
    assert "QQ 音乐/酷我混合后缀" in names
    assert "JOOX" in names


def test_no_raw_format_is_reported_as_protected():
    rows = protected_format_status()

    assert all(row["format"] != "原始音频" for row in rows)
