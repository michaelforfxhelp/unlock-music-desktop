import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig
from unlock_music_desktop.formats import registry


def test_registry_registers_raw_decoder():
    from unlock_music_desktop.formats.registry import registry as shared_registry

    assert shared_registry.is_registered("wav")
    assert shared_registry.is_registered("mp3")
    assert shared_registry.is_registered("flac")
