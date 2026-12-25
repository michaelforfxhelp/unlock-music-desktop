import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm import sniff_audio_format
from unlock_music_desktop.formats.ximalaya_tables import X2M_SCRAMBLE_TABLE, X3M_SCRAMBLE_TABLE


X2M_KEY = bytes((0x78, 0x6d, 0x6c, 0x79))
X3M_KEY = b"3989d111aad5613940f4fc44b639b292"


def process_x2m(data: bytes) -> bytes:
    if len(data) < 1024:
        raise DecodeError("invalid x2m file length")
    encrypted_header = data[:1024]
    output = bytearray(data)
    for dst_index, src_index in enumerate(X2M_SCRAMBLE_TABLE):
        output[dst_index] = encrypted_header[src_index] ^ X2M_KEY[dst_index % len(X2M_KEY)]
    return bytes(output)


def process_x3m(data: bytes) -> bytes:
    if len(data) < 1024:
        raise DecodeError("invalid x3m file length")
    encrypted_header = data[:1024]
    output = bytearray(data)
    for dst_index, src_index in enumerate(X3M_SCRAMBLE_TABLE):
        output[dst_index] = encrypted_header[src_index] ^ X3M_KEY[dst_index % len(X3M_KEY)]
    return bytes(output)


class XimalayaDecoder(Decoder):
    format_name = "喜马拉雅"
    extensions = ("x2m", "x3m")

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码喜马拉雅格式", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        ext = source.suffix.lower().lstrip(".")
        audio = process_x2m(data) if ext == "x2m" else process_x3m(data)
        output_format = sniff_audio_format(audio)
        if output_format == "bin":
            output_format = "m4a"

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
