import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, ProgressEvent
from unlock_music_desktop.formats.registry import DecoderRegistry
from unlock_music_desktop.formats.raw import RawAudioDecoder


async def progress(event: ProgressEvent) -> None:
    assert event.stage


def test_raw_decoder_copy(tmp_path):
    source = tmp_path / "song.flac"
    source.write_bytes(b"audio-data")
    output_dir = tmp_path / "output"
    decoder = RawAudioDecoder()

    registry = DecoderRegistry()
    registry.register(decoder)

    result = asyncio.run(decoder.decode(source, DecodeConfig(output_dir=output_dir), progress))

    assert result.output is not None
    assert result.output.read_bytes() == b"audio-data"
    assert result.output_format == "flac"


def test_registry_resolves_raw_format():
    registry = DecoderRegistry()
    registry.register(RawAudioDecoder())

    assert registry.is_registered("flac")
    assert registry.is_registered("MP3")
    assert registry.get("ogg").format_name == "原始音频"
