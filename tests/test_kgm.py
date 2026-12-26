import asyncio
import pytest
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


def test_kgm_decoder_rejects_invalid_header(tmp_path):
    source = tmp_path / "invalid.kgm"
    source.write_bytes(b"not-a-kgm-file".ljust(0x30, b"\x00"))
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


def test_kgm_python_runtime_matches_known_sample(tmp_path):
    import hashlib

    sample_dir = Path(__file__).resolve().parents[1] / "test-data"
    encrypted_files = list(sample_dir.glob("*.kgma"))
    reference_files = list(sample_dir.glob("*.flac"))
    if not encrypted_files or not reference_files:
        pytest.skip("Local KGM encrypted/reference fixture pair is unavailable")

    encrypted = encrypted_files[0]
    reference = reference_files[0]
    output = tmp_path / "decoded.flac"

    async def exercise():
        from unlock_music_desktop.formats.kgm_runtime import KgmRuntime

        await KgmRuntime().decode(encrypted, "kgma", output)

    asyncio.run(exercise())
    assert hashlib.sha256(output.read_bytes()).digest() == hashlib.sha256(
        reference.read_bytes()
    ).digest()
