import numpy as np
import pytest
from services.analyzer import analyze_file, calculate_diff, load_audio, measure_lufs


class TestAnalyzeFile:
    """analyze_file: ファイルパス → 全特徴量dict"""

    def test_calls_all_feature_extractors(self, mocker, stereo_wav):
        """5つの feature 関数すべてが呼ばれる"""
        mocker.patch("services.analyzer.load_audio", return_value=(np.zeros(44100), 44100))
        spies = {
            "spectral": mocker.patch("features.spectral.extract_spectral", return_value={}),
            "dynamics": mocker.patch("features.dynamics.extract_dynamics", return_value={}),
            "loudness": mocker.patch("features.loudness.extract_loudness", return_value={}),
            "transients": mocker.patch("features.transients.extract_transients", return_value={}),
            "stereo": mocker.patch("features.stereo.extract_stereo", return_value={}),
        }
        analyze_file(stereo_wav)
        for spy in spies.values():
            spy.assert_called_once()

    def test_returns_all_5_categories(self, mocker, stereo_wav):
        """結果に5カテゴリすべてのキーが含まれる"""
        mocker.patch("services.analyzer.load_audio", return_value=(np.zeros(44100), 44100))
        for mod in ["spectral", "dynamics", "loudness", "transients", "stereo"]:
            mocker.patch(f"features.{mod}.extract_{mod}", return_value={"dummy": 1})
        result = analyze_file(stereo_wav)
        assert set(result.keys()) == {"spectral", "dynamics", "loudness", "transients", "stereo"}

    def test_one_extractor_fails_others_still_run(self, mocker, stereo_wav):
        """1つのfeatureが例外 → 他は正常実行、失敗分はエラー情報を含む"""
        mocker.patch("services.analyzer.load_audio", return_value=(np.zeros(44100), 44100))
        mocker.patch("features.spectral.extract_spectral", side_effect=Exception("boom"))
        mocker.patch("features.dynamics.extract_dynamics", return_value={"ok": True})
        mocker.patch("features.loudness.extract_loudness", return_value={"ok": True})
        mocker.patch("features.transients.extract_transients", return_value={"ok": True})
        mocker.patch("features.stereo.extract_stereo", return_value={"ok": True})
        result = analyze_file(stereo_wav)
        assert result["spectral"] is None or "error" in result["spectral"]
        assert result["dynamics"]["ok"] is True

    def test_loads_audio_once_and_passes_to_all(self, mocker, stereo_wav):
        """音声ファイルの読み込みは1回のみ"""
        load_spy = mocker.patch("services.analyzer.load_audio", return_value=(np.zeros(44100), 44100))
        for mod in ["spectral", "dynamics", "loudness", "transients", "stereo"]:
            mocker.patch(f"features.{mod}.extract_{mod}", return_value={})
        analyze_file(stereo_wav)
        load_spy.assert_called_once()

    def test_analyze_file_with_trimming(self, mocker, stereo_wav):
        """start_time/end_time が load_audio に渡される"""
        load_spy = mocker.patch("services.analyzer.load_audio", return_value=(np.zeros(44100), 44100))
        for mod in ["spectral", "dynamics", "loudness", "transients", "stereo"]:
            mocker.patch(f"features.{mod}.extract_{mod}", return_value={})
        analyze_file(stereo_wav, start_time=1.0, end_time=2.5)
        load_spy.assert_called_once_with(stereo_wav, start_time=1.0, end_time=2.5)

    def test_mono_and_multichannel_passed_correctly(self, mocker, stereo_wav):
        """ステレオ音声ではmono版とmultichannel版が適切なextractorに渡される"""
        stereo_audio = np.random.randn(2, 44100).astype(np.float32)
        mocker.patch("services.analyzer.load_audio", return_value=(stereo_audio, 44100))
        spectral_spy = mocker.patch("features.spectral.extract_spectral", return_value={})
        loudness_spy = mocker.patch("features.loudness.extract_loudness", return_value={})
        stereo_spy = mocker.patch("features.stereo.extract_stereo", return_value={})
        mocker.patch("features.dynamics.extract_dynamics", return_value={})
        mocker.patch("features.transients.extract_transients", return_value={})
        analyze_file(stereo_wav)
        # spectral gets mono (1D)
        spectral_y = spectral_spy.call_args[0][0]
        assert spectral_y.ndim == 1
        # loudness/stereo get multichannel (2D)
        loudness_y = loudness_spy.call_args[0][0]
        assert loudness_y.ndim == 2
        stereo_y = stereo_spy.call_args[0][0]
        assert stereo_y.ndim == 2


class TestLoadAudio:
    """load_audio: トリミングパラメータのテスト"""

    def test_load_audio_with_trimming(self, mocker):
        """offset/durationがlibrosa.loadに渡される"""
        mock_load = mocker.patch("services.analyzer.librosa.load",
                                 return_value=(np.zeros(44100), 44100))
        load_audio("/fake.wav", start_time=1.0, end_time=3.0)
        mock_load.assert_called_once_with("/fake.wav", sr=44100, mono=False,
                                          offset=1.0, duration=2.0)

    def test_load_audio_without_trimming(self, mocker):
        """トリミングなしではoffset=0, duration=None"""
        mock_load = mocker.patch("services.analyzer.librosa.load",
                                 return_value=(np.zeros(44100), 44100))
        load_audio("/fake.wav")
        mock_load.assert_called_once_with("/fake.wav", sr=44100, mono=False,
                                          offset=0.0, duration=None)

    def test_load_audio_start_only(self, mocker):
        """start_timeのみ指定"""
        mock_load = mocker.patch("services.analyzer.librosa.load",
                                 return_value=(np.zeros(44100), 44100))
        load_audio("/fake.wav", start_time=2.0)
        mock_load.assert_called_once_with("/fake.wav", sr=44100, mono=False,
                                          offset=2.0, duration=None)


class TestMeasureLufs:
    """measure_lufs: 音声のLUFS値を測定"""

    def test_returns_finite_lufs(self, stereo_wav):
        """正常なステレオWAVからLUFS値を返す"""
        lufs = measure_lufs(stereo_wav)
        assert lufs is not None
        assert isinstance(lufs, float)
        assert np.isfinite(lufs)

    def test_with_trimming(self, stereo_wav):
        """トリミング付きでLUFS測定できる"""
        lufs = measure_lufs(stereo_wav, start_time=0.5, end_time=2.0)
        assert lufs is not None
        assert isinstance(lufs, float)

    def test_silence_returns_none(self, silence_wav):
        """無音ではNoneを返す"""
        lufs = measure_lufs(silence_wav)
        assert lufs is None


class TestAnalyzeFileWithGain:
    """analyze_file with gain_db: ラウドネスノーマライゼーション"""

    def test_gain_db_applies_to_audio(self, mocker, stereo_wav):
        """gain_dbが音声に適用される"""
        original = np.array([[0.5, 0.5], [0.3, 0.3]])
        mocker.patch("services.analyzer.load_audio", return_value=(original.copy(), 44100))
        captured = {}

        def capture_stereo(y, sr):
            captured["y"] = y
            return {}

        mocker.patch("features.spectral.extract_spectral", return_value={})
        mocker.patch("features.dynamics.extract_dynamics", return_value={})
        mocker.patch("features.loudness.extract_loudness", return_value={})
        mocker.patch("features.transients.extract_transients", return_value={})
        mocker.patch("features.stereo.extract_stereo", side_effect=capture_stereo)

        analyze_file(stereo_wav, gain_db=6.0)
        expected_gain = 10 ** (6.0 / 20)
        assert captured["y"].max() == pytest.approx(0.5 * expected_gain, rel=0.01)

    def test_no_gain_db_leaves_audio_unchanged(self, mocker, stereo_wav):
        """gain_db=Noneの場合は変更なし"""
        original = np.array([[0.5, 0.5], [0.3, 0.3]])
        mocker.patch("services.analyzer.load_audio", return_value=(original.copy(), 44100))
        captured = {}

        def capture_stereo(y, sr):
            captured["y"] = y
            return {}

        mocker.patch("features.spectral.extract_spectral", return_value={})
        mocker.patch("features.dynamics.extract_dynamics", return_value={})
        mocker.patch("features.loudness.extract_loudness", return_value={})
        mocker.patch("features.transients.extract_transients", return_value={})
        mocker.patch("features.stereo.extract_stereo", side_effect=capture_stereo)

        analyze_file(stereo_wav)
        assert captured["y"].max() == pytest.approx(0.5, rel=0.01)


class TestCalculateDiff:
    """calculate_diff: 2つの特徴量dict → 差分dict"""

    def test_returns_spectral_diff_for_each_band(self):
        ref = {"spectral": {"bands": {b: {"energy_db": -10} for b in ["sub","low","low_mid","mid","high_mid","high","air"]}}}
        inp = {"spectral": {"bands": {b: {"energy_db": -8} for b in ["sub","low","low_mid","mid","high_mid","high","air"]}}}
        diff = calculate_diff(ref, inp)
        assert len(diff["spectral_diff"]) == 7

    def test_diff_db_is_input_minus_reference(self):
        ref = {"spectral": {"bands": {"sub": {"energy_db": -12}}}, "dynamics": {"crest_factor_db": 5}}
        inp = {"spectral": {"bands": {"sub": {"energy_db": -9}}}, "dynamics": {"crest_factor_db": 3}}
        diff = calculate_diff(ref, inp)
        sub_diff = next(b for b in diff["spectral_diff"] if "Sub" in b["band"])
        assert sub_diff["diff_db"] == pytest.approx(3.0)

    def test_handles_none_values(self):
        ref = {"dynamics": {"crest_factor_db": None}}
        inp = {"dynamics": {"crest_factor_db": 5}}
        diff = calculate_diff(ref, inp)
        assert diff["crest_factor_diff_db"] is None

    def test_identical_inputs_zero_diff(self):
        data = {"spectral": {"bands": {"sub": {"energy_db": -10}}}, "dynamics": {"crest_factor_db": 3}}
        diff = calculate_diff(data, data)
        assert diff["spectral_diff"][0]["diff_db"] == 0
        assert diff["crest_factor_diff_db"] == 0
