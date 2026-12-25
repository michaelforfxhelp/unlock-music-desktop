import pytest

from unlock_music_desktop.core.interfaces import DecodeError
from unlock_music_desktop.formats.mg3d import decrypt_mg3d, find_mg3d_key


def test_mg3d_rejects_short_file():
    with pytest.raises(DecodeError, match="invalid mg3d"):
        find_mg3d_key(b"short")


def test_mg3d_rejects_when_no_valid_key_exists():
    with pytest.raises(DecodeError, match="no suitable key"):
        find_mg3d_key(bytes(0x400))
