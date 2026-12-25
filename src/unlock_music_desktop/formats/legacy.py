import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm import sniff_audio_format


KWM_HEADER_1 = b"yeeelion-kuwo-tme"
KWM_HEADER_2 = b"yeeelion-kuwo\x00\x00\x00\x00"
PREDEFINED_KEY = b"MoOtOiTvINGwd2E6n0E1i7L5t2IoOoNk"


def _trim_key(raw: str) -> bytes:
    if len(raw) > 32:
        raw = raw[:32]
    elif len(raw) < 32:
        raw = raw.ljust(32, raw)
    return raw.encode("ascii")


def decrypt_kwm(data: bytes) -> bytes:
    if not (data.startswith(KWM_HEADER_1) or data.startswith(KWM_HEADER_2)):
        return data if sniff_audio_format(data) in {"mp3", "flac", "m4a", "ogg", "wav"} else (_ for _ in ()).throw(DecodeError("not a valid kwm file"))
    if len(data) < 0x400:
        raise DecodeError("invalid kwm file length")

    file_key = data[0x18:0x20]
    key_raw = str(int.from_bytes(file_key, "little")).encode("ascii")
    key_trim = _trim_key(key_raw.decode("ascii"))
    mask = bytes(pre ^ key_trim[i] for i, pre in enumerate(PREDEFINED_KEY))
    audio = bytearray(data[0x400:])
    for index in range(len(audio)):
        audio[index] ^= mask[index % 32]
    return bytes(audio)


class KwMDecoder(Decoder):
    format_name = "酷我音乐"
    extensions = ("kwm",)

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("校验并解码 KWM", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        audio = decrypt_kwm(data)
        output_format = sniff_audio_format(audio)
        if output_format == "bin":
            raise DecodeError("unable to detect decrypted KWM audio format")

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)


class TmDecoder(Decoder):
    format_name = "QQ 音乐 TM"
    extensions = ("tm0", "tm2", "tm3", "tm6")

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("修复 TM 文件头", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        ext = "m4a" if source.suffix.lower() in {".tm2", ".tm6"} else "mp3"

        if ext == "m4a":
            data = bytearray(data)
            data[0:8] = b"\x00\x00\x00\x20ftyp"
            data = bytes(data)

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, ext)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, data)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=ext)


XM_FILE_TYPE_MAP = {b" WAV": "wav", b"FLAC": "flac", b" MP3": "mp3", b" A4M": "m4a"}
XM_HEADER = b"ifmt"
XM_HEADER_2 = b"\xfe\xfe\xfe\xfe"


def decrypt_xm(data: bytes) -> tuple[bytes, str]:
    if not (data.startswith(XM_HEADER) and data[8:12] == XM_HEADER_2):
        raise DecodeError("invalid xm file")
    if len(data) < 16:
        raise DecodeError("invalid xm file length")

    type_text = data[4:8]
    output_format = XM_FILE_TYPE_MAP.get(type_text)
    if output_format is None:
        raise DecodeError("unknown xm file type")

    key = data[0x0f]
    data_offset = int.from_bytes(data[0x0c:0x0f], "little")
    audio = bytearray(data[0x10:])
    for index in range(data_offset, len(audio)):
        audio[index] = ((audio[index] - key) & 0xff) ^ 0xff
    return bytes(audio), output_format


class XmDecoder(Decoder):
    format_name = "虾米音乐"
    extensions = ("xm",)

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码 XM", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        audio, output_format = decrypt_xm(data)

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
