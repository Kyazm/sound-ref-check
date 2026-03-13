import librosa
import pytest
from features.stereo import extract_stereo


def _load_multi(path):
    y, sr = librosa.load(path, sr=44100, mono=False)
    return y, sr


class TestExtractStereoContract:
    def test_returns_required_keys(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_stereo(y, sr)
        assert "ms_ratio" in result
        assert "correlation" in result
        assert "band_ms_ratio" in result

    def test_band_ms_ratio_has_7_bands(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_stereo(y, sr)
        assert len(result["band_ms_ratio"]) == 7

    def test_correlation_in_valid_range(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_stereo(y, sr)
        assert -1.0 <= result["correlation"] <= 1.0

    def test_ms_ratio_non_negative(self, stereo_wav):
        y, sr = _load_multi(stereo_wav)
        result = extract_stereo(y, sr)
        assert result["ms_ratio"] >= 0

    def test_mono_input_returns_mono_defaults(self, mono_wav):
        y, sr = _load_multi(mono_wav)
        result = extract_stereo(y, sr)
        assert result["ms_ratio"] == 0
        assert result["correlation"] == 1.0

    def test_silence_doesnt_raise(self, silence_wav):
        y, sr = _load_multi(silence_wav)
        result = extract_stereo(y, sr)
        assert result is not None
