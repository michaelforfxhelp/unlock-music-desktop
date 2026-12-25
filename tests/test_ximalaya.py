import pytest

from unlock_music_desktop.core.interfaces import DecodeError
from unlock_music_desktop.formats.ximalaya import process_x2m, process_x3m
from unlock_music_desktop.formats.ximalaya_tables import X2M_SCRAMBLE_TABLE, X3M_SCRAMBLE_TABLE


def test_ximalaya_tables_cover_all_indices():
    assert len(X2M_SCRAMBLE_TABLE) == 1024
    assert len(X3M_SCRAMBLE_TABLE) == 1024
    assert set(X2M_SCRAMBLE_TABLE) == set(range(1024))
    assert set(X3M_SCRAMBLE_TABLE) == set(range(1024))


def test_ximalaya_x2m_rejects_short_input():
    with pytest.raises(DecodeError, match="invalid x2m"):
        process_x2m(b"short")


def test_ximalaya_x3m_rejects_short_input():
    with pytest.raises(DecodeError, match="invalid x3m"):
        process_x3m(b"short")
