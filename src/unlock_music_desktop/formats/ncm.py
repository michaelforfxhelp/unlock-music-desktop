import asyncio
import base64
import json
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm import sniff_audio_format


NCM_MAGIC = b"CTENFDAM"
CORE_KEY = bytes.fromhex("687a4852416d736f356b496e62617857")
META_KEY = bytes.fromhex("2331346c6a6b5f215c5d2630553c2728")


def aes_ecb_decrypt(ciphertext: bytes, key: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.ECB()).decryptor()
    return decryptor.update(ciphertext) + decryptor.finalize()


def unpad_pkcs7(data: bytes) -> bytes:
    if not data:
        raise DecodeError("invalid AES plaintext")
    padding = data[-1]
    if padding < 1 or padding > 16 or data[-padding:] != bytes([padding]) * padding:
        raise DecodeError("invalid AES PKCS7 padding")
    return data[:-padding]


def get_key_data(data: bytes, offset: int = 10) -> tuple[bytes, int]:
    if len(data) < offset + 4:
        raise DecodeError("invalid ncm key section")
    key_len = struct.unpack_from("<I", data, offset)[0]
    offset += 4
    if key_len <= 0 or offset + key_len > len(data):
        raise DecodeError("invalid ncm key length")
    cipher_text = bytes(value ^ 0x64 for value in data[offset:offset + key_len])
    offset += key_len
    plaintext = unpad_pkcs7(aes_ecb_decrypt(cipher_text, CORE_KEY))
    if len(plaintext) <= 17:
        raise DecodeError("invalid ncm key plaintext")
    return plaintext[17:], offset


def get_key_box(data: bytes) -> tuple[bytes, int]:
    key_data, offset = get_key_data(data)
    box = list(range(256))
    j = 0
    for i in range(256):
        j = (box[i] + j + key_data[i % len(key_data)]) & 0xff
        box[i], box[j] = box[j], box[i]

    result = bytearray(256)
    for i in range(256):
        si = box[(i + 1) & 0xff]
        sj = box[(i + 1 + si) & 0xff]
        result[i] = box[(si + sj) & 0xff]
    return bytes(result), offset


def get_metadata(data: bytes, offset: int) -> tuple[dict, int]:
    if len(data) < offset + 4:
        raise DecodeError("invalid ncm metadata section")
    meta_len = struct.unpack_from("<I", data, offset)[0]
    offset += 4
    if meta_len == 0:
        return {}, offset
    if offset + meta_len > len(data):
        raise DecodeError("invalid ncm metadata length")
    cipher_text = bytes(value ^ 0x63 for value in data[offset:offset + meta_len])
    offset += meta_len

    if len(cipher_text) <= 22:
        return {}, offset
    try:
        base64_text = base64.b64decode(cipher_text[22:], validate=True)
        plaintext = unpad_pkcs7(aes_ecb_decrypt(base64_text, META_KEY)).decode("utf-8")
        label_index = plaintext.find(":")
        if label_index < 0:
            raise DecodeError("invalid ncm metadata label")
        label = plaintext[:label_index]
        payload = json.loads(plaintext[label_index + 1:])
        if label == "dj":
            payload = payload.get("mainMusic", {})
        return payload, offset
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DecodeError("invalid ncm metadata") from exc


def decrypt_ncm(data: bytes) -> tuple[bytes, dict]:
    if len(data) < 10 or not data.startswith(NCM_MAGIC):
        raise DecodeError("invalid ncm file")

    key_box, offset = get_key_box(data)
    metadata, offset = get_metadata(data, offset)
    if len(data) < offset + 5:
        raise DecodeError("invalid ncm CRC section")

    crc_gap = struct.unpack_from("<I", data, offset + 5)[0]
    offset += 13 + crc_gap
    if offset > len(data):
        raise DecodeError("invalid ncm audio offset")

    encrypted_audio = data[offset:]
    audio = bytes(value ^ key_box[index & 0xff] for index, value in enumerate(encrypted_audio))
    return audio, metadata


class NcmDecoder(Decoder):
    format_name = "网易云音乐"
    extensions = ("ncm",)

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码 NCM", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        audio, metadata = decrypt_ncm(data)
        output_format = metadata.get("format") or sniff_audio_format(audio)
        if output_format not in {"mp3", "flac", "m4a", "ogg", "wav"}:
            output_format = sniff_audio_format(audio)
        if output_format == "bin":
            raise DecodeError("unable to detect decrypted NCM audio format")

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
