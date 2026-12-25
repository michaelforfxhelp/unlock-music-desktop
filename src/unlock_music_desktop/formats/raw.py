import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, Decoder, ProgressCallback
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic


class RawAudioDecoder(Decoder):
    format_name = "原始音频"
    extensions = ("wav", "mp3", "flac", "m4a", "ogg")

    async def decode(
        self,
        source: Path,
        config: DecodeConfig,
        progress: ProgressCallback,
    ) -> DecodeResult:
        await progress(__import__("unlock_music_desktop.core.interfaces", fromlist=["ProgressEvent"]).ProgressEvent("读取文件", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)

        await progress(__import__("unlock_music_desktop.core.interfaces", fromlist=["ProgressEvent"]).ProgressEvent("识别格式", 1, 2))
        output_format = source.suffix.lstrip(".").lower()

        destination = self._destination(source, config, output_format)
        if destination is None:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))

        await progress(__import__("unlock_music_desktop.core.interfaces", fromlist=["ProgressEvent"]).ProgressEvent("写入输出", 1, 2))
        await write_atomic(destination, data)
        await progress(__import__("unlock_music_desktop.core.interfaces", fromlist=["ProgressEvent"]).ProgressEvent("完成", 2, 2))

        return DecodeResult(source=source, output=destination, output_format=output_format)

    @staticmethod
    def _destination(source: Path, config: DecodeConfig, output_format: str) -> Path | None:
        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return None
        return destination
