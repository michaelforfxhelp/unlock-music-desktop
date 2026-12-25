import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm import sniff_audio_format


def decrypt_xor_cache(data: bytes, key: int) -> bytes:
    return bytes(value ^ key for value in data)


class NcmCacheDecoder(Decoder):
    format_name = "网易云缓存"
    extensions = ("uc",)

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码网易云缓存", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        audio = decrypt_xor_cache(data, 163)
        output_format = sniff_audio_format(audio)
        if output_format == "bin":
            raise DecodeError("unable to detect decrypted NCM cache format")

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
