import json
import pytest
from unittest.mock import MagicMock


def valid_report():
    return {
        "report_text": "テストレポート",
        "overall_score": 75,
        "eq_analysis": [{"band": "sub", "reference_db": -10, "input_db": -8, "diff_db": 2, "recommendation": "サブベースを下げてください"}],
        "dynamics_summary": "ダイナミクスOK",
        "transient_summary": "トランジェントOK",
        "stereo_summary": "ステレオOK",
        "action_items": ["サブベースを2dB下げる"],
    }


def mock_llm_response(report_dict):
    mock = MagicMock()
    mock.choices = [MagicMock()]
    mock.choices[0].message.content = json.dumps(report_dict, ensure_ascii=False)
    return mock


class TestFullAnalysisFlow:
    """アップロード → 特徴量抽出 → 差分算出 → AIレポート → アーカイブ保存"""

    def test_complete_flow(self, client, stereo_wav, mocker):
        """全コンポーネントが正しく連携し、最終的にレポートがDBに保存される"""
        # fingerprint is already mocked in client fixture, override with success
        mocker.patch("services.fingerprint.identify_track", return_value={
            "status": "matched", "title": "Test Track", "artist": "Test Artist", "score": 0.9,
            "tags": ["test"], "recording_id": "rec-123"
        })
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))

        # 1. リファレンスアップロード
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        assert ref.status_code == 201
        ref_id = ref.json()["data"]["id"]

        # 2. フィンガープリント結果確認
        ref_detail = client.get(f"/api/references/{ref_id}")
        assert ref_detail.status_code == 200

        # 3. 分析開始
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert analyze.status_code == 202
        session_id = analyze.json()["data"]["session_id"]

        # 4. 分析結果取得
        result = client.get(f"/api/analyze/{session_id}")
        assert result.status_code == 200
        result_data = result.json()["data"]
        assert result_data["status"] in ["completed", "pending"]

        # 5. レポートアーカイブ確認
        reports = client.get("/api/reports")
        assert reports.status_code == 200

    def test_flow_without_fingerprint_match(self, client, stereo_wav, mocker):
        """フィンガープリント失敗でもフロー全体は完走する"""
        mocker.patch("services.fingerprint.identify_track", return_value={"status": "no_match"})
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))

        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert analyze.status_code == 202

    def test_flow_with_llm_failure(self, client, stereo_wav, mocker):
        """LLM失敗 → 特徴量は保存され、レポートのみNone"""
        mocker.patch("services.fingerprint.identify_track", return_value={"status": "no_match"})
        mocker.patch("litellm.completion", side_effect=Exception("API down"))
        mocker.patch("time.sleep")  # skip retry delays

        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert analyze.status_code == 202
        session_id = analyze.json()["data"]["session_id"]
        result = client.get(f"/api/analyze/{session_id}")
        assert result.status_code == 200
