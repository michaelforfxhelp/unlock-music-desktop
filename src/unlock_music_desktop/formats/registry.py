from unlock_music_desktop.core.interfaces import DecodeError
from unlock_music_desktop.formats.catalog import find_format


class DecoderRegistry:
    def __init__(self) -> None:
        self._decoders = {}

    def register(self, decoder) -> None:
        for extension in decoder.extensions:
            normalized = extension.lower().lstrip(".")
            self._decoders[normalized] = decoder

    def get(self, extension: str):
        normalized = extension.lower().lstrip(".")
        decoder = self._decoders.get(normalized)
        if decoder is None:
            spec = find_format(normalized)
            if spec is not None:
                raise DecodeError(
                    f"格式 {spec.name} ({normalized}) 已列入兼容清单，但解码器尚未实现"
                )
            raise DecodeError(f"不支持的文件格式：{normalized}")
        return decoder

    def is_registered(self, extension: str) -> bool:
        normalized = extension.lower().lstrip(".")
        return normalized in self._decoders


registry = DecoderRegistry()
