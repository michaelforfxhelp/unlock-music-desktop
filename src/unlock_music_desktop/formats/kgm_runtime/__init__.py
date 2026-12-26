import asyncio
import struct
from pathlib import Path


class KgmRuntimeError(RuntimeError):
    pass


# KGM mask tables and transform are derived from nullptr-0/KgmWasm (Apache-2.0).
_KGM_HEADER = bytes.fromhex("7cd532eb86027f4ba8afa68e0fff9914")
_VPR_HEADER = bytes.fromhex("0528bc96e9e45a4391aabdd07af53631")
_VPR_MASK_DIFF = bytes.fromhex("25dfe8a6751e750e2f80f32db8b6e31100")
_MASK_TABLE_1 = bytes.fromhex(
    "000000000000000000000000000000000001210161012101e101210161012101"
    "d223020242420202c2c2020242420202d3d3020363436303e3c3e303634363039"
    "4b494650404040484848484040404049595959504052505e585a585e5052505d"
    "6b696b6d6270606c6c68686c6c60606d7d79797d7d70607e7c7e787e7c7e7071"
    "8381878183818e9080808080808080819191919191919190809290969092909d"
    "a3a1a3a5a3a1a3ada2b0a0a4a4a0a0adbdb1b1b5b5b1b1bdbdb0a0b6b4b6b0"
    "b9cbc9c7c1c3c1c7c9cbc9c6d0c0c0c0c9d9d9d9d1d1d1d1d9d9d9d9d0c0d2"
    "d0ddebe9ebede3e1e3edebe9ebede2f0e0edfdf9f9fdfdf1f1fdfdf9f9fdfd"
    "f0e0f00200060002000e000200060002000f1"
)
_MASK_TABLE_2 = bytes.fromhex(
    "000000000000000000000000000000000001230167012301ef01230167012301"
    "df21020246460202cece020246460202dede020365476503edcfed0365476503"
    "9dbf9d63040404048c8c8c8c040404049c9c9c9c04052705eb8daf8deb052705"
    "dbbd9fbddb250606caca8e8ecaca0606dada9e9edada0607e9cbe98fe9cbe907"
    "193b197f193b19e70808080808080808181818181818181808092b096f092b09"
    "d7391b395f391b39d7290a0a4e4e0a0ad6d61a1a5e5e1a1ad6d60a0b6d4f6d"
    "0b95b7957b1d3f1d7b95b7956b0c0c0c0c949494941c1c1c1c949494940c0d"
    "2f0dd3b597b5d33d1f3dd3b597b5d32d0e0ed2d29696d2d21e1ed2d29696d2"
    "d20e0f00220066002200ee00220066002200fe"
)
_MASK_V2 = bytes.fromhex(
    "b8d53db2e9af788c8333715176a0cd372f3e358da9be98b7e78c22ce5a61df"
    "686989fea5b6dea977fcc8bdbde56d3e5a36ef694ebee1e9661cf3d902b6f212"
    "9b44d06fb93589b6466d73820669c1edd785c230dfa262be792d62623d0d7ebe"
    "48892302a0e4d57551320253fd163a213b160fc3b2bbb3e2ba3a3d13ecf60145"
    "84a5700f93490c64cd31d5cc4c07019e001a2390bf881e3baba63ec47347107"
    "e3b5ebce30084ff09d4e0890f5b58704ffb65d85c531bd3c8c6bfef98b0504"
    "f0feae583588c282c8467cdd09e47db2750caf46363e8977f1b4b0cc2c1214"
    "ccc58f59452a3f3d3e068f40023f35e0a7b93ddab12b213e884d7a79f0f324"
    "c551d043652dc03f3f94e42e93d61ef7cb6b39350"
)


def _mask_v1(offset: int) -> int:
    value = 0
    while offset >= 0x11:
        value ^= _MASK_TABLE_1[offset % 272]
        offset >>= 4
        value ^= _MASK_TABLE_2[offset % 272]
        offset >>= 4
    return value


def _mask_v2(offset: int) -> int:
    return _MASK_V2[offset % 272] ^ _mask_v1(offset >> 4)


def _transform_byte(value: int) -> int:
    return value ^ ((value & 0x0F) << 4)


def _decrypt_block(data: bytes, file_key: bytes, offset: int, is_vpr: bool) -> bytes:
    output = bytearray(len(data))
    for index, value in enumerate(data):
        position = offset + index
        decoded = _transform_byte(value ^ file_key[position % 17])
        decoded ^= _transform_byte(_mask_v2(position))
        if is_vpr:
            decoded ^= _VPR_MASK_DIFF[position % 17]
        output[index] = decoded
    return bytes(output)


def _decode_file(source: Path, output: Path, extension: str) -> dict[str, int | str]:
    is_vpr = extension == "vpr"
    expected_header = _VPR_HEADER if is_vpr else _KGM_HEADER
    file_size = source.stat().st_size
    if file_size < 0x30:
        raise KgmRuntimeError("file too small / not a KGM container")

    with source.open("rb") as input_file:
        header = input_file.read(0x30)
        if header[:16] != expected_header:
            label = "vpr" if is_vpr else "kgm(a)"
            raise KgmRuntimeError(f"Not a valid {label} file!")
        header_size = struct.unpack_from("<I", header, 0x10)[0]
        if header_size < 0x30 or header_size > file_size:
            raise KgmRuntimeError("Invalid KGM header size")

        file_key = header[0x1C:0x2C] + b"\x00"
        input_file.seek(header_size)
        offset = 0
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as output_file:
            while block := input_file.read(64 * 1024):
                output_file.write(_decrypt_block(block, file_key, offset, is_vpr))
                offset += len(block)

    return {"size": offset, "header_size": header_size}


class KgmRuntime:
    async def decode(self, source: Path, ext: str, output: Path) -> dict[str, int | str]:
        extension = ext.lower().lstrip(".")
        if extension not in {"kgm", "kgma", "vpr"}:
            raise KgmRuntimeError(f"Unsupported KGM extension: {extension}")
        try:
            return await asyncio.to_thread(_decode_file, source, output, extension)
        except OSError as exc:
            raise KgmRuntimeError(f"KGM file I/O failed: {exc}") from exc


__all__ = ["KgmRuntime", "KgmRuntimeError"]
