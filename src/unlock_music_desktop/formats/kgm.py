import asyncio
from pathlib import Path
from uuid import uuid4

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic
from unlock_music_desktop.formats.kgm_runtime import KgmRuntime, KgmRuntimeError


def sniff_audio_format(data: bytes) -> str:
    if data.startswith(b"ID3") or (len(data) >= 3 and data[:3] == b"\xff\xfb\x90"):
        return "mp3"
    if data.startswith(b"fLaC"):
        return "flac"
    if data.startswith(b"OggS"):
        return "ogg"
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return "wav"
    if data.startswith(b"ftyp") or data[4:8] == b"ftyp":
        return "m4a"
    return "bin"


class KgmDecoder(Decoder):
    format_name = "酷狗音乐"
    extensions = ("kgm", "kgma", "vpr")

    def __init__(self) -> None:
        self._runtime = KgmRuntime()

    async def decode(
        self,
        source: Path,
        config: DecodeConfig,
        progress: ProgressCallback,
    ) -> DecodeResult:
        await progress(ProgressEvent("校验并解码 KGM", 0, 1))
        ext = source.suffix.lower().lstrip(".")
        temporary_output = config.output_dir / f".unlock-music-kgm-{uuid4().hex}.tmp"
        config.output_dir.mkdir(parents=True, exist_ok=True)

        try:
            await self._runtime.decode(source, ext, temporary_output)
            data = await asyncio.to_thread(temporary_output.read_bytes)
        except KgmRuntimeError as exc:
            raise DecodeError(str(exc)) from exc
        finally:
            await asyncio.to_thread(temporary_output.unlink, missing_ok=True)
        output_format = sniff_audio_format(data)

        plan = OutputPlan(
            config.output_dir,
            ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME,
        )
        destination, should_write = plan.prepare_destination(source, output_format)
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))

        await write_atomic(destination, data)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format=output_format)
