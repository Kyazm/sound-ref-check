"""Dynamics feature extraction."""

import librosa
import numpy as np


def _to_db(value: float) -> float | None:
    if value <= 0:
        return None
    return float(20 * np.log10(value))


def extract_dynamics(y: np.ndarray, sr: int) -> dict:

    rms_val = np.sqrt(np.mean(y**2))
    peak_val = np.max(np.abs(y))

    rms_db = _to_db(rms_val)
    peak_db = _to_db(peak_val)

    if rms_db is None or peak_db is None:
        crest_factor_db = None
    else:
        crest_factor_db = float(peak_db - rms_db)

    # Dynamic range: max RMS - min RMS across frames
    frame_length = 2048
    hop_length = 512
    if len(y) < frame_length:
        dynamic_range_db = None
    else:
        rms_frames = librosa.feature.rms(y=y, frame_length=frame_length, hop_length=hop_length)[0]
        nonzero = rms_frames[rms_frames > 0]
        if len(nonzero) < 2:
            dynamic_range_db = None
        else:
            rms_db_frames = 20 * np.log10(nonzero)
            dynamic_range_db = float(np.max(rms_db_frames) - np.min(rms_db_frames))

    return {
        "rms_db": rms_db,
        "peak_db": peak_db,
        "crest_factor_db": crest_factor_db,
        "dynamic_range_db": dynamic_range_db,
    }
