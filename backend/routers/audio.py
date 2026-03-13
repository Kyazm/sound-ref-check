from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from deps import get_db
from db.database import Database
from utils.responses import error

router = APIRouter()


@router.get("/audio/{file_id}/stream")
def stream_audio(file_id: int, db: Database = Depends(get_db)):
    """音声ファイルをストリーミング配信"""
    record = db.get_audio_file(file_id)
    if not record:
        return error("NOT_FOUND", "Audio file not found", status_code=404)

    if not record.get("filepath"):
        return error("FILE_MISSING", "No file path recorded", status_code=404)

    filepath = Path(record["filepath"])
    if not filepath.exists():
        return error("FILE_MISSING", "Audio file not found on disk", status_code=404)

    media_types = {
        "wav": "audio/wav",
        "flac": "audio/flac",
        "mp3": "audio/mpeg",
        "aac": "audio/aac",
        "ogg": "audio/ogg",
        "m4a": "audio/mp4",
    }
    media_type = media_types.get(record["format"], "application/octet-stream")

    return FileResponse(
        path=str(filepath),
        media_type=media_type,
        filename=record["filename"],
    )
