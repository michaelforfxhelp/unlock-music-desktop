from unlock_music_desktop.formats.catalog import find_format


def test_all_web_route_extensions_are_cataloged():
    extensions = (
        "mg3d", "ncm", "uc", "xm", "wav", "mp3", "flac", "m4a", "ogg", "tm0", "tm3",
        "qmc0", "qmc3", "qmc2", "qmc4", "qmc6", "qmc8", "qmcflac", "qmcogg", "tkm",
        "bkcmp3", "bkcm4a", "bkcflac", "bkcwav", "bkcape", "bkcogg", "bkcwma",
        "mggl", "mflac", "mflac0", "mflach", "mgg", "mgg1", "mgg0", "mmp4",
        "666c6163", "6d7033", "6f6767", "6d3461", "776176", "tm2", "tm6", "cache",
        "vpr", "kgm", "kgma", "ofl_en", "x2m", "x3m",
    )
    missing = [extension for extension in extensions if find_format(extension) is None]
    assert missing == [], missing


def test_extension_normalization():
    assert find_format(".KGM") is not None
    assert find_format("mflac") is not None


def test_registry_reports_unimplemented_format():
    from unlock_music_desktop.formats.registry import DecoderRegistry
    from unlock_music_desktop.core.interfaces import DecodeError

    registry = DecoderRegistry()
    try:
        registry.get("kgm")
    except DecodeError as exc:
        assert "尚未实现" in str(exc)
    else:
        raise AssertionError("unimplemented formats must not silently decode")
