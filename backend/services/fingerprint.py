import acoustid
import musicbrainzngs
import config

musicbrainzngs.set_useragent("MixTeach", "0.1.0", "https://github.com/mixteach")
MIN_SCORE = 0.5


def identify_track(filepath: str) -> dict:
    try:
        results = list(acoustid.match(config.ACOUSTID_API_KEY, filepath))
    except Exception as e:
        return {"status": "error", "message": str(e)}

    for score, recording_id, title, artist in results:
        if score < MIN_SCORE:
            continue

        # Try to get more info from MusicBrainz
        tags: list[str] = []
        try:
            mb = musicbrainzngs.get_recording_by_id(
                recording_id, includes=["artists", "releases", "tags"]
            )
            recording = mb["recording"]
            title = recording.get("title", title)
            artist = recording.get("artist-credit-phrase", artist)
            tags = [t["name"] for t in recording.get("tag-list", [])]
        except Exception:
            pass  # Fall back to AcoustID data

        return {
            "status": "matched",
            "score": score,
            "title": title,
            "artist": artist,
            "tags": tags,
            "recording_id": recording_id,
        }

    return {"status": "no_match"}
