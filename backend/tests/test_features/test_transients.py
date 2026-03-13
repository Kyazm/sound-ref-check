import librosa
import pytest
from features.transients import extract_transients


def _load_mono(path):
    y, sr = librosa.load(path, sr=44100, mono=True)
    return y, sr


class TestExtractTransientsContract:
    def test_returns_required_keys(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_transients(y, sr)
        assert "onset_count" in result
        assert "onset_times_sec" in result
        assert "mean_onset_strength" in result

    def test_onset_count_is_int(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_transients(y, sr)
        assert isinstance(result["onset_count"], int)

    def test_onset_times_is_list(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_transients(y, sr)
        assert isinstance(result["onset_times_sec"], list)

    def test_onset_count_matches_times_length(self, stereo_wav):
        y, sr = _load_mono(stereo_wav)
        result = extract_transients(y, sr)
        assert result["onset_count"] == len(result["onset_times_sec"])

    def test_silence_zero_onsets(self, silence_wav):
        y, sr = _load_mono(silence_wav)
        result = extract_transients(y, sr)
        assert result["onset_count"] == 0
        assert result["onset_times_sec"] == []

    def test_mono_input_works(self, mono_wav):
        y, sr = _load_mono(mono_wav)
        result = extract_transients(y, sr)
        assert "onset_count" in result
