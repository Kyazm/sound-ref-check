from pathlib import Path

from fastapi import APIRouter, Depends, Query

from deps import get_db
from db.database import Database
from utils.responses import success, error

router = APIRouter()


@router.get("/references")
def list_references(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Database = Depends(get_db),
):
    result = db.list_references(page=page, per_page=per_page)
    return success(result)


@router.get("/references/{file_id}")
def get_reference(file_id: int, db: Database = Depends(get_db)):
    record = db.get_audio_file(file_id)
    if not record or record["role"] != "reference":
        return error("NOT_FOUND", "Reference not found", status_code=404)
    spectral = db.get_spectral_features(file_id)
    dynamics = db.get_dynamics_features(file_id)
    audio_feats = db.get_audio_features(file_id)
    return success({**record, "spectral": spectral, "dynamics": dynamics, "audio_features": audio_feats})


@router.delete("/references/{file_id}")
def delete_reference(file_id: int, db: Database = Depends(get_db)):
    record = db.get_audio_file(file_id)
    if not record:
        return error("NOT_FOUND", "Reference not found", status_code=404)
    # Delete actual file
    filepath = Path(record["filepath"])
    filepath.unlink(missing_ok=True)
    db.delete_audio_file(file_id)
    return success({"deleted": file_id})
