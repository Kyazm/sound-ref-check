import pytest
from services.fingerprint import identify_track


class TestIdentifyTrack:
    def test_success_returns_metadata(self, mocker):
        mocker.patch("acoustid.match", return_value=[
            (0.95, "rec-123", "Track", "Artist")
        ])
        mocker.patch("musicbrainzngs.get_recording_by_id", return_value={
            "recording": {"title": "Track", "artist-credit-phrase": "Artist", "tag-list": [{"name": "pop"}]}
        })
        result = identify_track("/any.wav")
        assert result["status"] == "matched"
        assert result["title"] == "Track"
        assert result["artist"] == "Artist"
        assert result["score"] == 0.95
        assert isinstance(result["tags"], list)

    def test_low_score_returns_no_match(self, mocker):
        mocker.patch("acoustid.match", return_value=[(0.3, "id", "T", "A")])
        result = identify_track("/any.wav")
        assert result["status"] == "no_match"

    def test_no_match_returns_no_match(self, mocker):
        mocker.patch("acoustid.match", return_value=[])
        result = identify_track("/any.wav")
        assert result["status"] == "no_match"

    def test_acoustid_error_returns_error(self, mocker):
        mocker.patch("acoustid.match", side_effect=Exception("timeout"))
        result = identify_track("/any.wav")
        assert result["status"] == "error"
        assert "timeout" in result["message"]

    def test_musicbrainz_error_falls_back_to_acoustid(self, mocker):
        mocker.patch("acoustid.match", return_value=[(0.9, "id", "Title", "Artist")])
        mocker.patch("musicbrainzngs.get_recording_by_id", side_effect=Exception("error"))
        result = identify_track("/any.wav")
        assert result["status"] == "matched"
        assert result["title"] == "Title"
        assert result["tags"] == []
