import asyncio
from pathlib import Path

from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic


def test_rename_policy_creates_numbered_destination(tmp_path):
    (tmp_path / "song.flac").write_bytes(b"existing")
    plan = OutputPlan(tmp_path, ConflictPolicy.RENAME)

    destination = plan.destination(Path("song.kgm"), "flac")

    assert destination == tmp_path / "song (1).flac"


def test_skip_and_overwrite_policies(tmp_path):
    existing = tmp_path / "song.flac"
    existing.write_bytes(b"existing")

    skip_destination, should_write = OutputPlan(tmp_path, ConflictPolicy.SKIP).prepare_destination(Path("song.kgm"), "flac")
    overwrite_destination, should_write_overwrite = OutputPlan(tmp_path, ConflictPolicy.OVERWRITE).prepare_destination(Path("song.kgm"), "flac")

    assert skip_destination == existing
    assert should_write is False
    assert overwrite_destination == existing
    assert should_write_overwrite is True


def test_preserve_relative_directories(tmp_path):
    source_root = tmp_path / "input"
    source = source_root / "artist" / "song.kgm"
    plan = OutputPlan(tmp_path / "output", ConflictPolicy.RENAME, True, (source_root,))

    destination = plan.destination(source, "flac")

    assert destination == tmp_path / "output" / "artist" / "song.flac"


def test_write_atomic_creates_output(tmp_path):
    destination = tmp_path / "nested" / "song.flac"

    result = asyncio.run(write_atomic(destination, b"audio"))

    assert result == destination.resolve()
    assert destination.read_bytes() == b"audio"
