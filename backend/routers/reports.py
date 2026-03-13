from fastapi import APIRouter, Depends, Query

from deps import get_db
from db.database import Database
from routers.analyze import _format_report
from utils.responses import success, error

router = APIRouter()


@router.get("/reports")
def list_reports(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Database = Depends(get_db),
):
    result = db.list_reports(page=page, per_page=per_page)
    return success(result)


@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Database = Depends(get_db)):
    deleted = db.delete_report(report_id)
    if not deleted:
        return error("NOT_FOUND", "Report not found", status_code=404)
    return success({"ok": True})


@router.get("/reports/{report_id}")
def get_report(report_id: int, db: Database = Depends(get_db)):
    report = db.get_report(report_id)
    if not report:
        return error("NOT_FOUND", "Report not found", status_code=404)

    session = db.get_session(report["session_id"])
    ref_file = db.get_audio_file(session["reference_file_id"]) if session else None
    input_file = db.get_audio_file(session["input_file_id"]) if session else None

    return success({
        "session_id": report["session_id"],
        "status": session["status"] if session else "unknown",
        "reference": ref_file,
        "input": input_file,
        "report": _format_report(report),
    })
