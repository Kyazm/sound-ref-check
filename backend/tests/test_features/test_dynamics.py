import librosa
import pytest
from features.dynamics import extract_dynamics


def _load_mono(path):
    y, sr = librosa.load(path, sr=44100, mono=True)
    return y, sr


class TestExtractDynamicsContract:
    def test_returns_required_keys(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_dynamics(y, sr)
        for key in ["rms_db", "peak_db", "crest_factor_db", "dynamic_range_db"]:
            assert key in result

    def test_values_are_numeric_or_none(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_dynamics(y, sr)
        for v in result.values():
            assert isinstance(v, (float, int, type(None)))

    def test_silence_returns_none_for_derived_values(self, silence_wav):
        y, sr = _load_mono(silence_wav)
        result = extract_dynamics(y, sr)
        assert result["crest_factor_db"] is None

    def test_mono_input_works(self, mono_wav):
        y, sr = _load_mono(mono_wav)
        result = extract_dynamics(y, sr)
        assert "rms_db" in result

    def test_short_input_works(self, short_wav):
        y, sr = _load_mono(short_wav)
        result = extract_dynamics(y, sr)
        assert result is not None
