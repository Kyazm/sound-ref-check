import pytest
from db.database import Database


class TestAudioFilesCRUD:
    def test_insert_and_get_by_id(self, db):
        file_id = db.insert_audio_file(filename="test.wav", filepath="/tmp/test.wav",
            format="wav", sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="abc123", role="reference")
        row = db.get_audio_file(file_id)
        assert row["filename"] == "test.wav"
        assert row["role"] == "reference"

    def test_duplicate_hash_raises_or_returns_existing(self, db):
        id1 = db.insert_audio_file(filename="a.wav", filepath="/a", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="dup123", role="reference")
        id2 = db.get_audio_file_by_hash("dup123")
        assert id2["id"] == id1

    def test_delete_removes_record(self, db):
        file_id = db.insert_audio_file(filename="del.wav", filepath="/del", format="wav",
            sample_rate=44100, channels=2, duration_sec=1.0,
            file_size_bytes=500, file_hash="del456", role="reference")
        db.delete_audio_file(file_id)
        assert db.get_audio_file(file_id) is None

    def test_list_references_with_pagination(self, db):
        for i in range(5):
            db.insert_audio_file(filename=f"ref{i}.wav", filepath=f"/ref{i}",
                format="wav", sample_rate=44100, channels=2, duration_sec=3.0,
                file_size_bytes=1000, file_hash=f"hash{i}", role="reference")
        page1 = db.list_references(page=1, per_page=3)
        assert len(page1["items"]) == 3
        assert page1["total"] == 5


class TestAnalysisSessionsCRUD:
    def test_create_session_and_update_status(self, db):
        ref_id = db.insert_audio_file(filename="r.wav", filepath="/r", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="ref1", role="reference")
        inp_id = db.insert_audio_file(filename="i.wav", filepath="/i", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="inp1", role="input")
        session_id = db.create_session(ref_id, inp_id)
        assert db.get_session(session_id)["status"] == "pending"
        db.update_session_status(session_id, "completed")
        assert db.get_session(session_id)["status"] == "completed"

    def test_save_and_retrieve_report(self, db):
        ref_id = db.insert_audio_file(filename="r2.wav", filepath="/r2", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="ref2", role="reference")
        inp_id = db.insert_audio_file(filename="i2.wav", filepath="/i2", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="inp2", role="input")
        session_id = db.create_session(ref_id, inp_id)
        report_id = db.save_report(session_id, report_text="テスト",
            features_diff={}, overall_score=80, model_used="test/model")
        report = db.get_report(report_id)
        assert report["overall_score"] == 80
        assert report["model_used"] == "test/model"


class TestFeatureStorage:
    def test_save_and_get_spectral_features(self, db):
        file_id = db.insert_audio_file(filename="s.wav", filepath="/s", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="spec1", role="reference")
        db.save_spectral_features(file_id, [
            {"band_name": "sub", "freq_low_hz": 20, "freq_high_hz": 60, "energy_db": -15, "peak_db": -10},
        ])
        features = db.get_spectral_features(file_id)
        assert len(features) == 1
        assert features[0]["band_name"] == "sub"

    def test_save_and_get_dynamics_features(self, db):
        file_id = db.insert_audio_file(filename="d.wav", filepath="/d", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="dyn1", role="reference")
        db.save_dynamics_features(file_id, rms_db=-9, peak_db=-6,
            crest_factor_db=3, dynamic_range_db=10,
            lufs_integrated=-14, lufs_short_term_max=-12)
        features = db.get_dynamics_features(file_id)
        assert features["lufs_integrated"] == -14
