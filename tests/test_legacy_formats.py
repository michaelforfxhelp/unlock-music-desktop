import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig
from unlock_music_desktop.formats.legacy import decrypt_kwm, decrypt_xm


async def progress(event):
    return None


def test_kwm_header_fallback_rejects_invalid_data(tmp_path):
    from unlock_music_desktop.core.interfaces import DecodeError

    try:
        decrypt_kwm(b"invalid")
    except DecodeError:
        pass
    else:
        raise AssertionError("invalid KWM header must be rejected")


def test_xm_decryption_round_trip():
    plain_audio = b"fLaC" + b"\x00" * 12
    encrypted_audio = bytearray(plain_audio)
    key = 0x11
    for index in range(len(encrypted_audio)):
        encrypted_audio[index] = (((encrypted_audio[index] ^ 0xff) & 0xff) + key) & 0xff

    source = b"ifmt" + b"FLAC" + (b"\xfe" * 4)
    source += bytes([0x00, 0x00, 0x00, key])
    source += b"\x00" * 0
    source += encrypted_audio

    # Add the XM header's 0x10-byte payload offset: payload starts after 16 bytes.
    source = source[:16] + source[16:] if len(source) >= 16 else source

    audio, ext = decrypt_xm(source)
    assert ext == "flac"
    assert audio[0:4] == plain_audio[0:4]


def test_tm_decoder_declares_extensions():
    from unlock_music_desktop.formats.legacy import TmDecoder

    decoder = TmDecoder()
    assert decoder.extensions == ("tm0", "tm2", "tm3", "tm6")
