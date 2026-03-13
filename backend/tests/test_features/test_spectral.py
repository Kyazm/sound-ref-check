import librosa
import pytest
from features.spectral import extract_spectral


def _load_mono(path):
    y, sr = librosa.load(path, sr=44100, mono=True)
    return y, sr


class TestExtractSpectralContract:
    def test_returns_required_keys(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_spectral(y, sr)
        assert "centroid_hz" in result
        assert "rolloff_hz" in result
        assert "bands" in result

    def test_bands_has_all_7_bands(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_spectral(y, sr)
        expected = {"sub", "low", "low_mid", "mid", "high_mid", "high", "air"}
        assert set(result["bands"].keys()) == expected

    def test_each_band_has_energy_and_peak(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_spectral(y, sr)
        for band_data in result["bands"].values():
            assert "energy_db" in band_data
            assert "peak_db" in band_data
            assert isinstance(band_data["energy_db"], (float, int, type(None)))

    def test_mono_input_returns_same_structure(self, mono_wav):
        y, sr = _load_mono(mono_wav)
        result = extract_spectral(y, sr)
        assert "bands" in result
        assert len(result["bands"]) == 7

    def test_silence_doesnt_raise(self, silence_wav):
        y, sr = _load_mono(silence_wav)
        result = extract_spectral(y, sr)
        assert result is not None

    def test_short_input_doesnt_raise(self, short_wav):
        y, sr = _load_mono(short_wav)
        result = extract_spectral(y, sr)
        assert result is not None
