import pytest
from fastapi.testclient import TestClient


class TestUploadEndpoint:
    def test_valid_wav_returns_201(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert "id" in data
        assert "file_hash" in data
        assert data["role"] == "reference"

    def test_response_contains_audio_metadata(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        data = resp.json()["data"]
        assert data["format"] == "wav"
        assert isinstance(data["sample_rate"], int)
        assert isinstance(data["channels"], int)
        assert isinstance(data["duration_sec"], float)

    def test_non_audio_returns_422(self, client, non_audio_file):
        with open(non_audio_file, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("fake.txt", f)}, data={"role": "reference"})
        assert resp.status_code == 422
        assert resp.json()["error"] is not None

    def test_missing_role_returns_422(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)})
        assert resp.status_code == 422

    def test_duplicate_upload_returns_existing_id(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            r1 = client.post("/api/upload", files={"file": ("a.wav", f)}, data={"role": "reference"})
        with open(stereo_wav, "rb") as f:
            r2 = client.post("/api/upload", files={"file": ("b.wav", f)}, data={"role": "reference"})
        assert r1.json()["data"]["id"] == r2.json()["data"]["id"]


class TestReferencesEndpoint:
    def test_list_returns_paginated(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        resp = client.get("/api/references")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "items" in data
        assert "total" in data

    def test_delete_returns_200(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            r = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        file_id = r.json()["data"]["id"]
        resp = client.delete(f"/api/references/{file_id}")
        assert resp.status_code == 200

    def test_delete_nonexistent_returns_404(self, client):
        resp = client.delete("/api/references/99999")
        assert resp.status_code == 404


class TestAnalyzeEndpoint:
    def test_analyze_returns_202_with_session_id(self, client, stereo_wav, mocker):
        mocker.patch("services.fingerprint.identify_track", return_value={"status": "no_match"})
        mocker.patch("services.ai_report.generate_report", return_value=None)
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert resp.status_code == 202
        assert "session_id" in resp.json()["data"]

    def test_analyze_nonexistent_reference_returns_404(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": "99999"},
                files={"input_file": ("input.wav", f)})
        assert resp.status_code == 404

    def test_get_analysis_result(self, client, stereo_wav, mocker):
        mocker.patch("services.fingerprint.identify_track", return_value={"status": "no_match"})
        mocker.patch("services.ai_report.generate_report", return_value=None)
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        session_id = resp.json()["data"]["session_id"]
        result = client.get(f"/api/analyze/{session_id}")
        assert result.status_code == 200
        assert "status" in result.json()["data"]


class TestSettingsEndpoint:
    def test_get_returns_current_model(self, client):
        resp = client.get("/api/settings")
        assert resp.status_code == 200
        assert "llm_model" in resp.json()["data"]

    def test_put_updates_model(self, client):
        resp = client.put("/api/settings", json={"llm_model": "openai/gpt-4o"})
        assert resp.status_code == 200
        get_resp = client.get("/api/settings")
        assert get_resp.json()["data"]["llm_model"] == "openai/gpt-4o"


class TestErrorFormat:
    def test_error_response_has_code_and_message(self, client, non_audio_file):
        with open(non_audio_file, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("fake.txt", f)}, data={"role": "reference"})
        body = resp.json()
        assert body["data"] is None
        assert "code" in body["error"]
        assert "message" in body["error"]
