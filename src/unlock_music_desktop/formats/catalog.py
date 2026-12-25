from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True, slots=True)
class FormatSpec:
    name: str
    extensions: tuple[str, ...]
    handler: str
    implemented: bool = False
    notes: str = ""


FORMAT_SPECS: tuple[FormatSpec, ...] = (
    FormatSpec("咪咕 Wav", ("mg3d",), "mg3d", notes="原工程支持；待实现并验证授权组件或算法移植"),
    FormatSpec("网易云音乐", ("ncm",), "ncm", notes="待实现受保护格式解码"),
    FormatSpec("网易云缓存", ("uc",), "ncm_cache", notes="待实现受保护格式解码"),
    FormatSpec("虾米音乐", ("xm",), "xm", notes="待实现原始格式回退与加密格式解码"),
    FormatSpec("酷我音乐", ("kwm",), "kwm", notes="待实现受保护格式解码"),
    FormatSpec("QQ 音乐/酷我混合后缀", ("qmc0", "qmc2", "qmc3", "qmc4", "qmc6", "qmc8", "qmcflac", "qmcogg", "tkm"), "qmc", notes="需经授权组件或算法移植实现"),
    FormatSpec("QQ 音乐 Moo/Moo 变体", ("bkcmp3", "bkcm4a", "bkcflac", "bkcwav", "bkcape", "bkcogg", "bkcwma"), "qmc", notes="需经授权组件或算法移植实现"),
    FormatSpec("QQ 音乐新格式", ("mggl", "mflac", "mflac0", "mflach", "mgg", "mgg1", "mgg0", "mmp4"), "qmc", notes="包含重复路由和版本差异，必须逐项样本验证"),
    FormatSpec("QQ 音乐微云", ("666c6163", "6d7033", "6f6767", "6d3461", "776176"), "qmc", notes="十六进制扩展名变体"),
    FormatSpec("QQ 音乐缓存", ("cache",), "qmc_cache", notes="待实现缓存格式识别与解码"),
    FormatSpec("QQ 音乐 TM", ("tm0", "tm2", "tm3", "tm6"), "tm", notes="原工程按 tm0/tm3 走原始 MP3，tm2/tm6 走单独解码"),
    FormatSpec("酷狗音乐", ("kgm", "kgma", "vpr"), "kgm", notes="待接入授权或可再分发组件"),
    FormatSpec("JOOX", ("ofl_en",), "joox", notes="需要用户提供其应用记录的 UUID"),
    FormatSpec("喜马拉雅", ("x2m", "x3m"), "ximalaya", notes="待实现原工程的头部重排和异或逻辑"),
    FormatSpec("原始音频", ("wav", "mp3", "flac", "m4a", "ogg"), "raw", notes="可作为元数据读取或复制处理器的后续基础"),
)


def normalize_extension(extension: str) -> str:
    return extension.lower().lstrip(".")


def iter_extension_specs(specs: Iterable[FormatSpec] = FORMAT_SPECS) -> Iterable[tuple[str, FormatSpec]]:
    for spec in specs:
        for extension in spec.extensions:
            yield extension, spec


EXTENSION_TO_FORMAT: dict[str, FormatSpec] = dict(iter_extension_specs())


def find_format(extension: str) -> Optional[FormatSpec]:
    return EXTENSION_TO_FORMAT.get(normalize_extension(extension))


def supported_extensions() -> tuple[str, ...]:
    return tuple(sorted(EXTENSION_TO_FORMAT))
