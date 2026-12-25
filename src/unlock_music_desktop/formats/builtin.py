from unlock_music_desktop.formats.cache import NcmCacheDecoder
from unlock_music_desktop.formats.legacy import KwMDecoder, TmDecoder, XmDecoder
from unlock_music_desktop.formats.mg3d import Mg3dDecoder
from unlock_music_desktop.formats.ncm import NcmDecoder
from unlock_music_desktop.formats.qmc import QmcDecoder
from unlock_music_desktop.formats.ximalaya import XimalayaDecoder
from unlock_music_desktop.formats.kgm import KgmDecoder
from unlock_music_desktop.formats.raw import RawAudioDecoder


def register_builtin_decoders(registry) -> None:
    registry.register(RawAudioDecoder())
    registry.register(KgmDecoder())
    registry.register(KwMDecoder())
    registry.register(XmDecoder())
    registry.register(TmDecoder())
    registry.register(NcmDecoder())
    registry.register(NcmCacheDecoder())
    registry.register(Mg3dDecoder())
    registry.register(QmcDecoder())
    registry.register(XimalayaDecoder())
