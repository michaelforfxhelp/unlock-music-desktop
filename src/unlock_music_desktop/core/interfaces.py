from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Awaitable, Callable, Mapping, Optional


ProgressCallback = Callable[["ProgressEvent"], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class ProgressEvent:
    stage: str
    processed: int = 0
    total: Optional[int] = None
    message: str = ""


@dataclass(frozen=True, slots=True)
class DecodeConfig:
    output_dir: Path
    overwrite: bool = False


@dataclass(frozen=True, slots=True)
class DecodeResult:
    source: Path
    output: Optional[Path] = None
    output_format: str = ""
    title: str = ""
    artist: str = ""
    album: str = ""
    warnings: tuple[str, ...] = field(default_factory=tuple)


class DecodeError(Exception):
    """Base error for expected format or I/O failures."""


class UnsupportedFormatError(DecodeError):
    pass


class Decoder(ABC):
    format_name: str
    extensions: tuple[str, ...]

    @abstractmethod
    async def decode(
        self,
        source: Path,
        config: DecodeConfig,
        progress: ProgressCallback,
    ) -> DecodeResult:
        """Decode source and write the result according to config."""
