import hashlib
import logging
import uuid
from pathlib import Path

import soundfile as sf
from fastapi import APIRouter, Depends, File, Form, UploadFile

import config
from deps import get_db
from db.database import Database
from services.analyzer import analyze_file, calculate_diff, measure_lufs
from services.ai_report import generate_report
from services.feature_storage import save_features
from utils.responses import success, error

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/analyze", status_code=202)
async def start_analysis(
    reference_id: str = Form(...),
    input_file: UploadFile | None = File(None),
    input_audio_id: str | None = Form(None),
    ref_start_time: float | None = Form(None),
    ref_end_time: float | None = Form(None),
    input_start_time: float | None = Form(None),
    input_end_time: float | None = Form(None),
    normalize_loudness: bool = Form(False),
    analysis_mode: str = Form("mix"),
    db: Database = Depends(get_db),
):
    # Validate reference exists
    ref_record = db.get_audio_file(int(reference_id))
    if not ref_record:
        return error("NOT_FOUND", "Reference not found", status_code=404)

    # Resolve input: either by existing audio_id or by uploading a new file
    if input_audio_id:
        inp_record = db.get_audio_file(int(input_audio_id))
        if not inp_record:
            return error("NOT_FOUND", "Input audio not found", status_code=404)
        input_file_id = inp_record["id"]
        input_path = inp_record["filepath"]
    elif input_file:
        # Save input file
        ext = Path(input_file.filename or "").suffix.lower()
        if ext not in config.ALLOWED_EXTENSIONS:
            return error("UNSUPPORTED_FORMAT", f"Unsupported: {ext}", status_code=422)

        content = await input_file.read()
        file_hash = hashlib.sha256(content).hexdigest()

        # Check for existing input
        existing = db.get_audio_file_by_hash(file_hash)
        if existing:
            input_file_id = existing["id"]
            input_path = existing["filepath"]
        else:
            saved_name = f"{uuid.uuid4()}{ext}"
            saved_path = config.UPLOAD_DIR / saved_name
            saved_path.write_bytes(content)

            try:
                info = sf.info(str(saved_path))
            except Exception as e:
                logger.warning("Failed to read audio metadata for %s: %s", saved_path, e)
                saved_path.unlink(missing_ok=True)
                return error("INVALID_AUDIO", "Invalid audio file", status_code=422)

            input_file_id = db.insert_audio_file(
                filename=input_file.filename or saved_name,
                filepath=str(saved_path),
                format=ext.lstrip("."),
                sample_rate=info.samplerate,
                channels=info.channels,
                duration_sec=info.duration,
                file_size_bytes=len(content),
                file_hash=file_hash,
                role="input",
            )
            input_path = str(saved_path)
    else:
        return error("MISSING_INPUT", "input_file or input_audio_id is required", status_code=422)

    # Loudness normalization: match input LUFS to reference
    gain_db = None
    if normalize_loudness:
        ref_lufs = measure_lufs(ref_record["filepath"], start_time=ref_start_time, end_time=ref_end_time)
        inp_lufs = measure_lufs(input_path, start_time=input_start_time, end_time=input_end_time)
        if ref_lufs is not None and inp_lufs is not None:
            gain_db = ref_lufs - inp_lufs
            logger.info("Loudness normalization: ref=%.1f LUFS, input=%.1f LUFS, gain=%.1f dB",
                        ref_lufs, inp_lufs, gain_db)

    # Extract features for input
    input_features = analyze_file(input_path, start_time=input_start_time, end_time=input_end_time, gain_db=gain_db)
    save_features(db, input_file_id, input_features)

    # Get reference features
    ref_features = analyze_file(ref_record["filepath"], start_time=ref_start_time, end_time=ref_end_time)

    # Calculate diff
    diff = calculate_diff(ref_features, input_features)

    # Create session
    session_id = db.create_session(
        int(reference_id), input_file_id,
        ref_start_sec=ref_start_time, ref_end_sec=ref_end_time,
        input_start_sec=input_start_time, input_end_sec=input_end_time,
        analysis_mode=analysis_mode,
    )

    # Generate AI report
    context = {
        "track_title": ref_record.get("track_title"),
        "artist_name": ref_record.get("artist_name"),
    }
    try:
        report = generate_report(diff, context, mode=analysis_mode)
    except Exception as e:
        logger.warning("AI report generation failed: %s", e)
        report = None

    if report:
        db.save_report(
            session_id,
            report_text=report.report_text,
            features_diff=diff,
            overall_score=report.overall_score,
            model_used=config.LLM_MODEL,
            eq_recommendations=[b.model_dump() for b in report.eq_analysis] if report.eq_analysis else None,
            dynamics_recommendations={
                "summary": report.dynamics_summary,
                "transient_summary": report.transient_summary,
                "stereo_summary": report.stereo_summary,
                "action_items": report.action_items,
            },
        )
        db.update_session_status(session_id, "completed")
    else:
        # Save session with diff even without AI report
        db.save_report(
            session_id,
            report_text="AI report generation failed or was skipped.",
            features_diff=diff,
        )
        db.update_session_status(session_id, "completed")

    return success({"session_id": session_id}, status_code=202)


def _format_report(raw: dict | None) -> dict | None:
    """Transform DB report dict to frontend-expected format."""
    if not raw:
        return None
    dyn = raw.get("dynamics_recommendations") or {}
    return {
        "report_text": raw.get("report_text", ""),
        "overall_score": raw.get("overall_score", 0),
        "eq_analysis": raw.get("eq_recommendations") or [],
        "dynamics_summary": dyn.get("summary", ""),
        "transient_summary": dyn.get("transient_summary", ""),
        "stereo_summary": dyn.get("stereo_summary", ""),
        "action_items": dyn.get("action_items") or [],
    }


@router.get("/analyze/{session_id}")
def get_analysis(session_id: int, db: Database = Depends(get_db)):
    session = db.get_session(session_id)
    if not session:
        return error("NOT_FOUND", "Session not found", status_code=404)

    report = db.get_report_by_session(session_id)
    return success({
        "session_id": session["id"],
        "status": session["status"],
        "reference_file_id": session["reference_file_id"],
        "input_file_id": session["input_file_id"],
        "created_at": session["created_at"],
        "completed_at": session["completed_at"],
        "report": _format_report(report),
    })
