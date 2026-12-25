from unlock_music_desktop.formats.qmc import QMC_FORMAT_MAP, QmcDecoder


def test_qmc_core_format_map():
    assert QMC_FORMAT_MAP["qmc0"] == "mp3"
    assert QMC_FORMAT_MAP["qmcflac"] == "flac"
    assert QMC_FORMAT_MAP["mgg"] == "ogg"
    assert QMC_FORMAT_MAP["mmp4"] == "mp4"


def test_qmc_decoder_extensions_match_map():
    decoder = QmcDecoder()
    assert set(decoder.extensions) == set(QMC_FORMAT_MAP)
