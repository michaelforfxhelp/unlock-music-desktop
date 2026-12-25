from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from unlock_music_desktop.core.interfaces import DecodeConfig, DecodeResult, DecodeError, Decoder, ProgressCallback


class ComponentStatus(str, Enum):
    NOT_AUDITED = "not_audited"
    AVAILABLE = "available"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class LicensedComponent:
    name: str
    source: str
    license_name: str
    windows_x64: bool
    status: ComponentStatus = ComponentStatus.NOT_AUDITED


@dataclass(frozen=True, slots=True)
class ProtectedFormatSpec:
    format_name: str
    extensions: tuple[str, ...]
    component: Optional[LicensedComponent] = None


PROTECTED_COMPONENTS: tuple[LicensedComponent, ...] = (
    LicensedComponent("KGM", "未指定获授权组件", "未审核", False),
    LicensedComponent("QMC", "未指定获授权组件", "未审核", False),
    LicensedComponent("NCM", "未指定获授权组件", "未审核", False),
)


class LicensedProtectedDecoder(Decoder):
    """Base guard for formats that require a separately licensed native component."""

    def __init__(self, format_name: str, extensions: tuple[str, ...], component: LicensedComponent) -> None:
        self.format_name = format_name
        self.extensions = extensions
        self.component = component

    async def decode(
        self,
        source: Path,
        config: DecodeConfig,
        progress: ProgressCallback,
    ) -> DecodeResult:
        if self.component.status is not ComponentStatus.AVAILABLE:
            raise DecodeError(
                f"{self.format_name} 未接入已审核、可再分发且支持 Windows x64 的授权组件；"
                f"拒绝未经授权的解码处理。组件：{self.component.name}"
            )
        raise DecodeError(f"授权组件已声明，但 {self.format_name} 的运行时适配尚未实现")
