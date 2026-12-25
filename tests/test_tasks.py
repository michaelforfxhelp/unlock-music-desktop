from pathlib import Path

from unlock_music_desktop.core.tasks import scan_paths


def test_sync_scan_preview(tmp_path):
    import asyncio

    (tmp_path / "song.kgm").write_bytes(b"kgm")
    subdir = tmp_path / "subdir"
    subdir.mkdir()
    (subdir / "song.flac").write_bytes(b"flac")

    non_recursive = asyncio.run(scan_paths([tmp_path], recursive=False))
    recursive = asyncio.run(scan_paths([tmp_path], recursive=True))

    assert Path(tmp_path / "song.kgm") in non_recursive
    assert subdir / "song.flac" not in non_recursive
    assert subdir / "song.flac" in recursive
