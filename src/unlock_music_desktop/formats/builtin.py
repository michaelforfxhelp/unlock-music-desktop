from unlock_music_desktop.formats.kgm import KgmDecoder
from unlock_music_desktop.formats.raw import RawAudioDecoder


def register_builtin_decoders(registry) -> None:
    registry.register(RawAudioDecoder())
    registry.register(KgmDecoder())
