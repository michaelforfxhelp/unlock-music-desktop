from unlock_music_desktop.formats.cache import decrypt_xor_cache


def test_ncm_cache_xor_round_trip():
    plain = b"ID3\x04\x00"
    encrypted = decrypt_xor_cache(plain, 163)

    assert decrypt_xor_cache(encrypted, 163) == plain
