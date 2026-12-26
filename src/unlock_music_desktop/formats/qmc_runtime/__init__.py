import asyncio
import base64
import math
import struct
from pathlib import Path
from typing import Protocol


class QmcRuntimeError(RuntimeError):
    pass


# Cipher and key handling are derived from nullptr-0/QmcWasm (Apache-2.0).
_STATIC_BOX = bytes.fromhex(
    "77483273def2c0c895ec30b251c3e1a09ee69dcffa7f14d1ceb8dcc34a6793d6"
    "28c29170ca8da2a4f00861907e6fa2e0ebae3eb667c792f491b5f66c5e8440f7"
    "f31b027fd5ab418928f425cc5211ad4368a6418b84b5ff2c924a26d8476a7c95"
    "61cce6cbbb3f47588975c375a1d9afcc087317dcaa9aa21641d8a206c68bfc66"
    "349fcf1823a00a74e72b277092e9af37e68ca7bc62659cc208c988b3f343ac74"
    "2c0fd4afa1c30164954e489ff43578957a39d66aa06d40e84fa8ef111df31b3f"
    "3f07dd6f5b193019fbef0e37f00ecd1649fe5347131abda4f14019600eed6809"
    "065f4dcf3d1afe2077e4d9daf9a42b761c71db00bcfd0c6ca547f7f600794a11"
)


_QMC_V2_PREFIX = b"QQMusic EncV2,Key:"
_QMC_V2_MIX_KEY_1 = bytes.fromhex("3338365a4a592140232a24255e262928")
_QMC_V2_MIX_KEY_2 = bytes.fromhex("2a2a232128232425265e6131635a2c54")
_TEA_DELTA = 0x9E3779B9
_UINT32_MASK = 0xFFFFFFFF


def _tea_decrypt_block(block: bytes, key: bytes) -> bytes:
    if len(block) != 8 or len(key) != 16:
        raise QmcRuntimeError("Invalid Tencent TEA block or key length")
    y, z = struct.unpack(">2I", block)
    words = struct.unpack(">4I", key)
    total = (_TEA_DELTA * 16) & _UINT32_MASK
    for _ in range(16):
        z = (z - (((y << 4) + words[2]) ^ (y + total) ^ ((y >> 5) + words[3]))) & _UINT32_MASK
        y = (y - (((z << 4) + words[0]) ^ (z + total) ^ ((z >> 5) + words[1]))) & _UINT32_MASK
        total = (total - _TEA_DELTA) & _UINT32_MASK
    return struct.pack(">2I", y, z)


def _decrypt_tencent_tea(data: bytes, key: bytes) -> bytes:
    if len(data) < 16 or len(data) % 8:
        raise QmcRuntimeError("Invalid Tencent TEA ciphertext length")

    block = bytearray(_tea_decrypt_block(bytes(data[:8]), key))
    pad_length = block[0] & 0x07
    output_length = len(data) - 1 - pad_length - 2 - 7
    if output_length < 0:
        raise QmcRuntimeError("Invalid Tencent TEA padding")

    previous_cipher = bytearray(8)
    current_cipher = bytearray(data[:8])
    input_offset = 8
    block_offset = 1 + pad_length

    def next_block() -> None:
        nonlocal block, previous_cipher, current_cipher, input_offset, block_offset
        if input_offset + 8 > len(data):
            raise QmcRuntimeError("Truncated Tencent TEA ciphertext")
        previous_cipher = current_cipher
        current_cipher = bytearray(data[input_offset : input_offset + 8])
        block = bytearray(left ^ right for left, right in zip(block, current_cipher))
        block = bytearray(_tea_decrypt_block(bytes(block), key))
        input_offset += 8
        block_offset = 0

    salt_remaining = 2
    while salt_remaining:
        if block_offset < 8:
            block_offset += 1
            salt_remaining -= 1
        else:
            next_block()

    output = bytearray()
    while len(output) < output_length:
        if block_offset < 8:
            output.append(block[block_offset] ^ previous_cipher[block_offset])
            block_offset += 1
        else:
            next_block()

    for index in range(1, 8):
        if block[index] != previous_cipher[index]:
            raise QmcRuntimeError("Tencent TEA padding check failed")
    return bytes(output)


def _decrypt_v2_key(key: bytes) -> bytes:
    if not key.startswith(_QMC_V2_PREFIX):
        return key
    payload = key[len(_QMC_V2_PREFIX) :]
    payload = _decrypt_tencent_tea(payload, _QMC_V2_MIX_KEY_1)
    payload = _decrypt_tencent_tea(payload, _QMC_V2_MIX_KEY_2)
    try:
        decoded = base64.b64decode(payload, validate=True)
    except ValueError as exc:
        raise QmcRuntimeError("Unable to decode QMC v2 key") from exc
    if len(decoded) < 16:
        raise QmcRuntimeError("QMC v2 key is too short")
    return decoded


def _decrypt_qmc_key(raw_key: bytes) -> bytes:
    try:
        decoded = base64.b64decode(raw_key, validate=True)
    except ValueError as exc:
        raise QmcRuntimeError("Unable to decode embedded QMC key") from exc
    if len(decoded) < 16:
        raise QmcRuntimeError("Embedded QMC key is too short")

    decoded = _decrypt_v2_key(decoded)
    simple_key = bytes(
        int(abs(math.tan(106.0 + index * 0.1)) * 100.0) & 0xFF
        for index in range(8)
    )
    tea_key = bytes(value for pair in zip(simple_key, decoded[:8]) for value in pair)
    decrypted_tail = _decrypt_tencent_tea(decoded[8:], tea_key)
    return decoded[:8] + decrypted_tail


class _QmcCipher(Protocol):
    def decrypt(self, data: bytes, offset: int) -> bytes:
        ...


class _StaticCipher(_QmcCipher):
    def decrypt(self, data: bytes, offset: int) -> bytes:
        output = bytearray(len(data))
        for index, value in enumerate(data):
            position = offset + index
            if position > 0x7FFF:
                position %= 0x7FFF
            output[index] = value ^ _STATIC_BOX[(position * position + 27) & 0xFF]
        return bytes(output)


class _MapCipher(_QmcCipher):
    def __init__(self, key: bytes) -> None:
        self.key = key

    def decrypt(self, data: bytes, offset: int) -> bytes:
        if not self.key:
            raise QmcRuntimeError("Embedded QMC key is empty")
        output = bytearray(len(data))
        for index, value in enumerate(data):
            position = offset + index
            if position > 0x7FFF:
                position %= 0x7FFF
            key_index = (position * position + 71214) % len(self.key)
            rotate = (key_index & 7) + 4
            rotate %= 8
            key_byte = self.key[key_index]
            mask = ((key_byte << rotate) | (key_byte >> rotate)) & 0xFF
            output[index] = value ^ mask
        return bytes(output)


class _Rc4Cipher(_QmcCipher):
    _FIRST_SEGMENT_SIZE = 0x80
    _SEGMENT_SIZE = 5120

    def __init__(self, key: bytes) -> None:
        self.key = key
        if not key:
            raise QmcRuntimeError("Embedded QMC key is empty")
        state = bytearray(index & 0xFF for index in range(len(key)))
        swap_index = 0
        for index in range(len(key)):
            swap_index = (state[index] + swap_index + key[index % len(key)]) % len(key)
            state[index], state[swap_index] = state[swap_index], state[index]
        self._state = state
        hash_value = 1
        for value in key:
            if not value:
                continue
            next_hash = (hash_value * value) & _UINT32_MASK
            if next_hash == 0 or next_hash <= hash_value:
                break
            hash_value = next_hash
        self._hash = hash_value

    def _segment_key(self, segment_id: int) -> int:
        seed = self.key[segment_id % len(self.key)]
        if seed == 0:
            raise QmcRuntimeError("Invalid QMC key segment seed")
        value = int((float(self._hash) / ((segment_id + 1) * seed)) * 100.0)
        return value % len(self.key)

    def decrypt(self, data: bytes, offset: int) -> bytes:
        output = bytearray(data)
        cursor = 0
        position = offset

        while cursor < len(output) and position < self._FIRST_SEGMENT_SIZE:
            key_index = self._segment_key(position)
            output[cursor] ^= self.key[key_index]
            cursor += 1
            position += 1

        while cursor < len(output):
            segment_id = position // self._SEGMENT_SIZE
            segment_offset = position % self._SEGMENT_SIZE
            segment_length = min(
                len(output) - cursor,
                self._SEGMENT_SIZE - segment_offset,
            )
            skip_length = segment_offset + self._segment_key(segment_id)
            state = bytearray(self._state)
            j = 0
            k = 0
            for stream_offset in range(-skip_length, segment_length):
                j = (j + 1) % len(self.key)
                k = (state[j] + k) % len(self.key)
                state[j], state[k] = state[k], state[j]
                if stream_offset >= 0:
                    output[cursor + stream_offset] ^= state[(state[j] + state[k]) % len(self.key)]
            cursor += segment_length
            position += segment_length

        return bytes(output)


def _prepare_decoder(source: Path, extension: str, file_size: int) -> tuple[_QmcCipher, int, str]:
    if file_size < 4:
        raise QmcRuntimeError("QMC file is too small")
    with source.open("rb") as input_file:
        input_file.seek(max(0, file_size - 2 * 1024 * 1024))
        tail_data = input_file.read()
        if len(tail_data) < 4:
            raise QmcRuntimeError("QMC footer is truncated")

        marker = tail_data[-4:]
        key_size = 0
        tail_size = 0
        song_id = "0"
        cipher_type = "static"

        if marker == b"STag":
            raise QmcRuntimeError("QMC STag files are not supported")
        if marker == b"QTag":
            if len(tail_data) < 8:
                raise QmcRuntimeError("QMC QTag footer is truncated")
            key_size = struct.unpack(">I", tail_data[-8:-4])[0]
            tail_size = 8
            cipher_type = "map"
        elif ".qmc" in extension or ".m" in extension:
            footer_size = struct.unpack("<I", marker)[0]
            if footer_size < 0x400:
                key_size = footer_size
                tail_size = 4
                cipher_type = "map"

        if key_size > file_size - tail_size or key_size > len(tail_data) - tail_size:
            raise QmcRuntimeError("Embedded QMC key exceeds the available file data")

        key = b""
        if key_size:
            key_start = file_size - tail_size - key_size
            input_file.seek(key_start)
            key = input_file.read(key_size)
            if len(key) != key_size:
                raise QmcRuntimeError("Unable to read embedded QMC key")
            if marker == b"QTag":
                fields = key.split(b",")
                if len(fields) != 3:
                    raise QmcRuntimeError("Unable to parse QMC QTag key")
                try:
                    key = fields[0]
                    song_id = fields[1].decode("ascii")
                    int(fields[2].decode("ascii"))
                except (UnicodeDecodeError, ValueError) as exc:
                    raise QmcRuntimeError("Unable to parse QMC QTag metadata") from exc
            key = _decrypt_qmc_key(key)

    if cipher_type == "map" and not key:
        raise QmcRuntimeError("Embedded QMC key is empty")
    if cipher_type == "map" and len(key) > 300:
        cipher: _QmcCipher = _Rc4Cipher(key)
    elif cipher_type == "map":
        cipher = _MapCipher(key)
    else:
        cipher = _StaticCipher()
    return cipher, tail_size + key_size, song_id


def _decode_file(source: Path, output: Path, extension: str) -> dict[str, int | str]:
    file_size = source.stat().st_size
    cipher, tail_size, song_id = _prepare_decoder(source, f".{extension}", file_size)
    payload_size = file_size - tail_size
    output.parent.mkdir(parents=True, exist_ok=True)

    offset = 0
    with source.open("rb") as input_file, output.open("wb") as output_file:
        remaining = payload_size
        while remaining:
            block = input_file.read(min(64 * 1024, remaining))
            if not block:
                raise QmcRuntimeError("QMC audio payload is truncated")
            output_file.write(cipher.decrypt(block, offset))
            offset += len(block)
            remaining -= len(block)
    return {"size": offset, "tail_size": tail_size, "song_id": song_id}


class QmcRuntime:
    async def decode(self, source: Path, ext: str, output: Path) -> dict[str, int | str]:
        extension = ext.lower().lstrip(".")
        if not extension:
            raise QmcRuntimeError("QMC extension is required")
        try:
            return await asyncio.to_thread(_decode_file, source, output, extension)
        except OSError as exc:
            raise QmcRuntimeError(f"QMC file I/O failed: {exc}") from exc


__all__ = ["QmcRuntime", "QmcRuntimeError"]
