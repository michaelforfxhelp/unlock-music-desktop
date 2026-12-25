import pytest

from unlock_music_desktop.core.interfaces import DecodeError
from unlock_music_desktop.formats.ncm import decrypt_ncm, get_key_box


def test_ncm_rejects_invalid_magic():
    with pytest.raises(DecodeError, match="invalid ncm file"):
        decrypt_ncm(b"not-ncm")


def test_ncm_rejects_truncated_key_section():
    with pytest.raises(DecodeError, match="invalid ncm key section"):
        decrypt_ncm(b"CTENFDAM" + b"\x00" * 2)


def test_ncm_key_box_rejects_missing_key_ciphertext():
    data = b"CTENFDAM\x00\x00" + b"\x10\x00\x00\x00"
    with pytest.raises(DecodeError, match="invalid ncm key length"):
        get_key_box(data)
