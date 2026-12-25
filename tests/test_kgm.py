import asyncio
from pathlib import Path

from unlock_music_desktop.formats.kgm import KgmDecoder


def test_kgm_sniffs_common_audio_formats():
    from unlock_music_desktop.formats.kgm import sniff_audio_format

    assert sniff_audio_format(b"fLaCdata") == "flac"
    assert sniff_audio_format(b"ID3data") == "mp3"
    assert sniff_audio_format(b"OggSdata") == "ogg"
    assert sniff_audio_format(b"RIFFxxxxWAVEdata") == "wav"


def test_kgm_decoder_declares_supported_extensions():
    decoder = KgmDecoder()

    assert decoder.format_name == "酷狗音乐"
    assert decoder.extensions == ("kgm", "kgma", "vpr")


def test_kgm_worker_rejects_invalid_header(tmp_path):
    import os

    source = tmp_path / "invalid.kgm"
    source.write_bytes(b"not-a-kgm-file")
    output = tmp_path / "invalid-output.bin"

    async def exercise():
        from unlock_music_desktop.formats.kgm_runtime import KgmRuntime, KgmRuntimeError

        try:
            await KgmRuntime().decode(source, "kgm", output)
        except KgmRuntimeError as exc:
            assert "Not a valid kgm(a) file" in str(exc)
        else:
            raise AssertionError("invalid KGM header must be rejected")

    asyncio.run(exercise())
