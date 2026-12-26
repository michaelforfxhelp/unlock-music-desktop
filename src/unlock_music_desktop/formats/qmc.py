import asyncio
from pathlib import Path
from uuid import uuid4

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm import sniff_audio_format
from unlock_music_desktop.formats.qmc_runtime import QmcRuntime, QmcRuntimeError


QMC_FORMAT_MAP = {
    "mgg": "ogg", "mgg0": "ogg", "mggl": "ogg", "mgg1": "ogg",
    "mflac": "flac", "mflac0": "flac", "mflach": "flac",
    "mmp4": "mp4",
    "qmcflac": "flac", "qmcogg": "ogg",
    "qmc0": "mp3", "qmc3": "mp3",
    "qmc2": "ogg", "qmc4": "ogg", "qmc6": "ogg", "qmc8": "ogg",
    "bkcmp3": "mp3", "bkcm4a": "m4a", "bkcflac": "flac", "bkcwav": "wav",
    "bkcape": "ape", "bkcogg": "ogg", "bkcwma": "wma", "tkm": "m4a",
    "666c6163": "flac", "6d7033": "mp3", "6f6767": "ogg", "6d3461": "m4a", "776176": "wav",
}


class QmcDecoder(Decoder):
    format_name = "QQ 音乐/QMC"
    extensions = tuple(QMC_FORMAT_MAP)

    def __init__(self) -> None:
        self._runtime = QmcRuntime()

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码 QMC", 0, 1))
        ext = source.suffix.lower().lstrip(".")
        output_format = QMC_FORMAT_MAP.get(ext, "")
        if not output_format:
            raise DecodeError(f"unsupported qmc type: {ext}")

        temporary_output = config.output_dir / f".unlock-music-qmc-{uuid4().hex}.tmp"
        config.output_dir.mkdir(parents=True, exist_ok=True)
        try:
            await self._runtime.decode(source, ext, temporary_output)
            data = await asyncio.to_thread(temporary_output.read_bytes)
        except QmcRuntimeError as exc:
            raise DecodeError(str(exc)) from exc
        finally:
            await asyncio.to_thread(temporary_output.unlink, missing_ok=True)
        detected = sniff_audio_format(data)
        if detected != "bin":
            output_format = detected

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, data)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
