import hashlib
import logging
import uuid
from pathlib import Path

import soundfile as sf
from fastapi import APIRouter, Depends, File, Form, UploadFile

import config
from deps import get_db
from db.database import Database
from services.analyzer import analyze_file
from services.feature_storage import save_features
from services.fingerprint import identify_track
from utils.responses import success, error

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/upload", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    role: str = Form(...),
    db: Database = Depends(get_db),
):
    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        return error("UNSUPPORTED_FORMAT", f"Unsupported file extension: {ext}", status_code=422)

    # Read file content
    content = await file.read()

    # Compute SHA-256 hash
    file_hash = hashlib.sha256(content).hexdigest()

    # Check for duplicates
    existing = db.get_audio_file_by_hash(file_hash)
    if existing:
        existing_fp_status = "skipped"
        existing_fp_meta: dict = {}
        if existing.get("role") == "reference":
            if existing.get("track_title"):
                existing_fp_status = "matched"
                existing_fp_meta = {
                    "track_title": existing.get("track_title"),
                    "artist_name": existing.get("artist_name"),
                    "acoustid_score": existing.get("acoustid_score"),
                }
            else:
                existing_fp_status = "no_match"
        return success({
            "id": existing["id"],
            "file_hash": existing["file_hash"],
            "role": existing["role"],
            "format": existing["format"],
            "sample_rate": existing["sample_rate"],
            "channels": existing["channels"],
            "duration_sec": existing["duration_sec"],
            "fingerprint_status": existing_fp_status,
            **existing_fp_meta,
        }, status_code=201)

    # Save file
    saved_name = f"{uuid.uuid4()}{ext}"
    saved_path = config.UPLOAD_DIR / saved_name
    saved_path.write_bytes(content)

    # Extract audio metadata
    try:
        info = sf.info(str(saved_path))
    except Exception as e:
        logger.warning("Failed to read audio metadata for %s: %s", saved_path, e)
        saved_path.unlink(missing_ok=True)
        return error("INVALID_AUDIO", "Could not read audio metadata", status_code=422)

    file_id = db.insert_audio_file(
        filename=file.filename or saved_name,
        filepath=str(saved_path),
        format=ext.lstrip("."),
        sample_rate=info.samplerate,
        channels=info.channels,
        duration_sec=info.duration,
        file_size_bytes=len(content),
        file_hash=file_hash,
        role=role,
    )

    # Fingerprint identification (for references)
    fingerprint_status = "skipped"
    fp_meta: dict = {}
    if role == "reference":
        fp_result = identify_track(str(saved_path))
        fingerprint_status = fp_result["status"]
        if fingerprint_status == "matched":
            db.update_audio_file_metadata(
                file_id,
                track_title=fp_result.get("title"),
                artist_name=fp_result.get("artist"),
                acoustid_score=fp_result.get("score"),
                musicbrainz_id=fp_result.get("recording_id"),
                tags=",".join(fp_result.get("tags", [])),
            )
            fp_meta = {
                "track_title": fp_result.get("title"),
                "artist_name": fp_result.get("artist"),
                "acoustid_score": fp_result.get("score"),
            }

    # Feature extraction
    features = analyze_file(str(saved_path))
    save_features(db, file_id, features)

    return success({
        "id": file_id,
        "file_hash": file_hash,
        "role": role,
        "format": ext.lstrip("."),
        "sample_rate": info.samplerate,
        "channels": info.channels,
        "duration_sec": info.duration,
        "fingerprint_status": fingerprint_status,
        **fp_meta,
    }, status_code=201)
