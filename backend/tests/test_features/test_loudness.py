import librosa
import numpy as np
import pytest
from features.loudness import extract_loudness


def _load_multi(path):
    y, sr = librosa.load(path, sr=44100, mono=False)
    return y, sr


class TestExtractLoudnessContract:
    def test_returns_required_keys(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_loudness(y, sr)
        assert "lufs_integrated" in result
        assert "lufs_short_term_max" in result

    def test_lufs_is_float_or_none(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_loudness(y, sr)
        assert isinstance(result["lufs_integrated"], (float, type(None)))

    def test_silence_integrated_is_none(self, silence_wav):
        y, sr = _load_multi(silence_wav)
        result = extract_loudness(y, sr)
        assert result["lufs_integrated"] is None

    def test_short_file_short_term_is_none(self, short_wav):
        y, sr = _load_multi(short_wav)
        result = extract_loudness(y, sr)
        assert result["lufs_short_term_max"] is None

    def test_mono_input_works(self, mono_wav):
        y, sr = _load_multi(mono_wav)
        result = extract_loudness(y, sr)
        assert result["lufs_integrated"] is not None
