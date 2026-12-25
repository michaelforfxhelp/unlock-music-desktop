import asyncio
from pathlib import Path

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback, ProgressEvent
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan, write_atomic


SEGMENT_SIZE = 0x20


def find_mg3d_key(data: bytes) -> bytes:
    if len(data) < 0x100:
        raise DecodeError("invalid mg3d file length")

    possible_keys: list[bytes] = []
    header = bytearray(data[:0x100])

    for offset in range(SEGMENT_SIZE, SEGMENT_SIZE * 20, SEGMENT_SIZE):
        candidate = data[offset:offset + SEGMENT_SIZE]
        if len(candidate) != SEGMENT_SIZE or not all(0x30 <= value <= 0x39 or 0x41 <= value <= 0x46 for value in candidate):
            continue

        decrypted = bytes(value - candidate[index % SEGMENT_SIZE] & 0xff for index, value in enumerate(header))
        if decrypted[0:4] != b"RIFF" or decrypted[8:16] != b"WAVEfmt ":
            continue

        fmt_chunk_size = int.from_bytes(decrypted[0x10:0x14], "little")
        if fmt_chunk_size not in (16, 18, 40):
            continue

        first_chunk_offset = 0x14 + fmt_chunk_size
        if first_chunk_offset + 8 > len(decrypted):
            continue
        chunk_name = decrypted[first_chunk_offset:first_chunk_offset + 4]
        if not all(0x20 <= value <= 0x7e for value in chunk_name):
            continue

        chunk_size = int.from_bytes(decrypted[first_chunk_offset + 4:first_chunk_offset + 8], "little")
        second_chunk_offset = first_chunk_offset + 8 + chunk_size
        if second_chunk_offset <= len(decrypted):
            second_chunk_name = decrypted[second_chunk_offset:second_chunk_offset + 4]
            if len(second_chunk_name) == 4 and not all(0x20 <= value <= 0x7e for value in second_chunk_name):
                continue

        possible_keys.append(candidate)

    if not possible_keys:
        raise DecodeError("ERROR: no suitable key discovered")
    return possible_keys[0]


def decrypt_mg3d(data: bytes) -> bytes:
    key = find_mg3d_key(data)
    return bytes(value - key[index % SEGMENT_SIZE] & 0xff for index, value in enumerate(data))


class Mg3dDecoder(Decoder):
    format_name = "咪咕音乐"
    extensions = ("mg3d",)

    async def decode(self, source: Path, config: DecodeConfig, progress: ProgressCallback) -> DecodeResult:
        await progress(ProgressEvent("解码咪咕 MG3D", 0, 1))
        data = await asyncio.to_thread(source.read_bytes)
        audio = decrypt_mg3d(data)

        plan = OutputPlan(config.output_dir, ConflictPolicy.OVERWRITE if config.overwrite else ConflictPolicy.RENAME)
        destination, should_write = plan.prepare_destination(source, "wav")
        if not should_write:
            return DecodeResult(source=source, warnings=("目标文件已存在，按跳过策略保留未修改",))
        await write_atomic(destination, audio)
        await progress(ProgressEvent("完成", 1, 1))
        return DecodeResult(source=source, output=destination, output_format="wav")
