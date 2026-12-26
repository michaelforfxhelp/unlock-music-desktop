import asyncio
import base64
import math
import struct

from unlock_music_desktop.formats.qmc import QMC_FORMAT_MAP, QmcDecoder


_TEA_DELTA = 0x9E3779B9
_UINT32_MASK = 0xFFFFFFFF


def _tea_encrypt_block(block, key):
    y, z = struct.unpack(">2I", block)
    words = struct.unpack(">4I", key)
    total = 0
    for _ in range(16):
        total = (total + _TEA_DELTA) & _UINT32_MASK
        y = (y + (((z << 4) + words[0]) ^ (z + total) ^ ((z >> 5) + words[1]))) & _UINT32_MASK
        z = (z + (((y << 4) + words[2]) ^ (y + total) ^ ((y >> 5) + words[3]))) & _UINT32_MASK
    return struct.pack(">2I", y, z)


def _encrypt_tencent_tea(data, key):
    pad_length = (-(len(data) + 1 + 2 + 7)) % 8
    padded = (
        bytes([pad_length])
        + bytes(pad_length)
        + bytes(2)
        + data
        + bytes(7)
    )
    previous_plain = bytes(8)
    previous_cipher = bytes(8)
    encrypted = bytearray()
    for offset in range(0, len(padded), 8):
        plain = padded[offset : offset + 8]
        mixed = bytes(a ^ b for a, b in zip(plain, previous_cipher))
        cipher = bytes(a ^ b for a, b in zip(_tea_encrypt_block(mixed, key), previous_plain))
        encrypted.extend(cipher)
        previous_plain = mixed
        previous_cipher = cipher
    return bytes(encrypted)


def _encrypt_qmc_key(key):
    simple_key = bytes(
        int(abs(math.tan(106.0 + index * 0.1)) * 100.0) & 0xFF
        for index in range(8)
    )
    tea_key = bytes(value for pair in zip(simple_key, key[:8]) for value in pair)
    return base64.b64encode(
        key[:8] + _encrypt_tencent_tea(key[8:], tea_key)
    )


def _encrypt_qmc_v2_key(key):
    mix_key_1 = bytes.fromhex("3338365a4a592140232a24255e262928")
    mix_key_2 = bytes.fromhex("2a2a232128232425265e6131635a2c54")
    payload = base64.b64encode(key)
    encrypted = _encrypt_tencent_tea(payload, mix_key_2)
    encrypted = _encrypt_tencent_tea(encrypted, mix_key_1)
    return base64.b64encode(b"QQMusic EncV2,Key:" + encrypted)


def test_qmc_core_format_map():
    assert QMC_FORMAT_MAP["qmc0"] == "mp3"
    assert QMC_FORMAT_MAP["qmcflac"] == "flac"
    assert QMC_FORMAT_MAP["mgg"] == "ogg"
    assert QMC_FORMAT_MAP["mmp4"] == "mp4"


def test_qmc_decoder_extensions_match_map():
    decoder = QmcDecoder()
    assert set(decoder.extensions) == set(QMC_FORMAT_MAP)


def test_qmc_static_cipher_uses_absolute_offsets():
    from unlock_music_desktop.formats.qmc_runtime import _StaticCipher

    cipher = _StaticCipher()
    data = bytes(range(128))
    decoded = cipher.decrypt(data, 0)
    split = cipher.decrypt(data[:43], 0) + cipher.decrypt(data[43:], 43)
    assert split == decoded
    assert cipher.decrypt(decoded, 0) == data


def test_qmc_map_cipher_is_chunk_boundary_independent():
    from unlock_music_desktop.formats.qmc_runtime import _MapCipher

    cipher = _MapCipher(b"embedded-test-key")
    data = bytes(range(256)) * 8
    decoded = cipher.decrypt(data, 0)
    split = (
        cipher.decrypt(data[:317], 0)
        + cipher.decrypt(data[317:1201], 317)
        + cipher.decrypt(data[1201:], 1201)
    )
    assert split == decoded
    assert cipher.decrypt(decoded, 0) == data


def test_qmc_rc4_cipher_is_chunk_boundary_independent():
    from unlock_music_desktop.formats.qmc_runtime import _Rc4Cipher

    cipher = _Rc4Cipher(b"embedded-test-key-rc4")
    data = bytes(range(1, 256)) * 50
    decoded = cipher.decrypt(data, 0)
    split = (
        cipher.decrypt(data[:3001], 0)
        + cipher.decrypt(data[3001:8193], 3001)
        + cipher.decrypt(data[8193:], 8193)
    )
    assert split == decoded
    assert cipher.decrypt(decoded, 0) == data


def test_qmc_runtime_decodes_static_file_without_external_runtime(tmp_path):
    from unlock_music_desktop.formats.qmc_runtime import (
        QmcRuntime,
        _STATIC_BOX,
        _StaticCipher,
    )

    expected = bytearray(b"fLaC" + bytes(range(64)))
    footer = struct.pack("<I", 0x400)
    for offset, value in zip(range(len(expected) - 4, len(expected)), footer):
        mask = _STATIC_BOX[(offset * offset + 27) & 0xFF]
        expected[offset] = value ^ mask
    encrypted = _StaticCipher().decrypt(bytes(expected), 0)

    source = tmp_path / "synthetic.qmc0"
    output = tmp_path / "decoded.flac"
    source.write_bytes(encrypted)

    async def exercise():
        return await QmcRuntime().decode(source, "qmc0", output)

    result = asyncio.run(exercise())
    assert result["size"] == len(expected)
    assert output.read_bytes() == bytes(expected)


def test_qmc_runtime_decodes_embedded_map_key_and_qtag_song_id(tmp_path):
    from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, _MapCipher

    key = bytes(range(1, 33))
    payload = b"fLaC" + bytes(range(80))
    encrypted_payload = _MapCipher(key).decrypt(payload, 0)
    encoded_key = _encrypt_qmc_key(key)
    qtag_key = encoded_key + b",123456,2"
    source = tmp_path / "embedded.qmcflac"
    output = tmp_path / "decoded.flac"
    source.write_bytes(
        encrypted_payload
        + qtag_key
        + struct.pack(">I", len(qtag_key))
        + b"QTag"
    )

    async def exercise():
        return await QmcRuntime().decode(source, "qmcflac", output)

    result = asyncio.run(exercise())
    assert result["song_id"] == "123456"
    assert output.read_bytes() == payload


def test_qmc_runtime_decodes_standard_embedded_map_key(tmp_path):
    from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, _MapCipher

    key = bytes(range(1, 33))
    payload = b"fLaC" + bytes(range(80))
    encrypted_payload = _MapCipher(key).decrypt(payload, 0)
    encoded_key = _encrypt_qmc_key(key)
    source = tmp_path / "standard-key.qmcflac"
    output = tmp_path / "decoded.flac"
    source.write_bytes(
        encrypted_payload + encoded_key + struct.pack("<I", len(encoded_key))
    )

    async def exercise():
        return await QmcRuntime().decode(source, "qmcflac", output)

    result = asyncio.run(exercise())
    assert result["size"] == len(payload)
    assert output.read_bytes() == payload


def test_qmc_runtime_decodes_v2_wrapped_embedded_key(tmp_path):
    from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, _MapCipher

    key = bytes(range(1, 33))
    payload = b"fLaC" + bytes(range(80))
    encrypted_payload = _MapCipher(key).decrypt(payload, 0)
    encoded_key = _encrypt_qmc_v2_key(base64.b64decode(_encrypt_qmc_key(key)))
    qtag_key = encoded_key + b",654321,2"
    source = tmp_path / "wrapped.qmcflac"
    output = tmp_path / "decoded.flac"
    source.write_bytes(
        encrypted_payload
        + qtag_key
        + struct.pack(">I", len(qtag_key))
        + b"QTag"
    )

    async def exercise():
        return await QmcRuntime().decode(source, "qmcflac", output)

    result = asyncio.run(exercise())
    assert result["song_id"] == "654321"
    assert output.read_bytes() == payload


def test_qmc_runtime_decodes_long_embedded_rc4_key(tmp_path):
    from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, _Rc4Cipher

    key = bytes(index % 251 + 1 for index in range(320))
    payload = b"fLaC" + bytes(range(256)) * 80
    encrypted_payload = _Rc4Cipher(key).decrypt(payload, 0)
    encoded_key = _encrypt_qmc_key(key)
    source = tmp_path / "long-key.qmc0"
    output = tmp_path / "decoded.flac"
    source.write_bytes(
        encrypted_payload
        + encoded_key
        + struct.pack("<I", len(encoded_key))
    )

    async def exercise():
        return await QmcRuntime().decode(source, "qmc0", output)

    result = asyncio.run(exercise())
    assert result["size"] == len(payload)
    assert output.read_bytes() == payload


def test_qmc_runtime_rejects_empty_embedded_key(tmp_path):
    import pytest

    from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, QmcRuntimeError

    source = tmp_path / "empty-key.qmc0"
    output = tmp_path / "decoded.bin"
    source.write_bytes(b"audio" + struct.pack("<I", 0))

    async def exercise():
        return await QmcRuntime().decode(source, "qmc0", output)

    with pytest.raises(QmcRuntimeError, match="Embedded QMC key is empty"):
        asyncio.run(exercise())
