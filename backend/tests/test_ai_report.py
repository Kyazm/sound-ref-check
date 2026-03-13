import json
import pytest
from unittest.mock import MagicMock
from services.ai_report import generate_report, AnalysisReport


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


def mock_llm_raw(text):
    mock = MagicMock()
    mock.choices = [MagicMock()]
    mock.choices[0].message.content = text
    return mock


def sample_diff():
    return {"spectral_diff": [{"band": "sub", "diff_db": -3.0}], "crest_factor_diff_db": 2.0}


def sample_context():
    return {"track_title": "Test Track", "artist_name": "Test Artist"}


class TestGenerateReport:
    def test_calls_litellm_with_correct_model(self, mocker):
        mocker.patch("services.ai_report.LLM_MODEL", "test/model")
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        generate_report(sample_diff(), sample_context())
        completion.assert_called_once()
        assert completion.call_args.kwargs["model"] == "test/model"

    def test_returns_pydantic_model(self, mocker):
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        result = generate_report(sample_diff(), sample_context())
        assert isinstance(result, AnalysisReport)
        assert isinstance(result.overall_score, int)
        assert isinstance(result.eq_analysis, list)
        assert isinstance(result.action_items, list)

    def test_system_prompt_contains_engineer_persona(self, mocker):
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        generate_report(sample_diff(), sample_context())
        system_msg = completion.call_args.kwargs["messages"][0]
        assert system_msg["role"] == "system"
        assert "ミキシング" in system_msg["content"] or "エンジニア" in system_msg["content"]

    def test_diff_data_included_in_user_message(self, mocker):
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        diff = {"spectral_diff": [{"band": "sub", "diff_db": -3.0}]}
        generate_report(diff, sample_context())
        user_msg = completion.call_args.kwargs["messages"][1]
        assert "sub" in user_msg["content"]

    def test_retries_on_api_error(self, mocker):
        mocker.patch("litellm.completion", side_effect=[
            Exception("rate limit"),
            mock_llm_response(valid_report()),
        ])
        mocker.patch("time.sleep")  # skip sleep in tests
        result = generate_report(sample_diff(), sample_context())
        assert result is not None

    def test_returns_none_after_max_retries(self, mocker):
        mocker.patch("litellm.completion", side_effect=Exception("error"))
        mocker.patch("time.sleep")
        result = generate_report(sample_diff(), sample_context())
        assert result is None

    def test_invalid_json_from_llm_returns_none(self, mocker):
        mocker.patch("litellm.completion", return_value=mock_llm_raw("not json"))
        mocker.patch("time.sleep")
        result = generate_report(sample_diff(), sample_context())
        assert result is None
