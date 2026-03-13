"""Stereo field feature extraction."""

import numpy as np
from scipy.signal import butter, sosfilt


_BANDS = {
    "sub": (20, 60),
    "low": (60, 200),
    "low_mid": (200, 500),
    "mid": (500, 2000),
    "high_mid": (2000, 6000),
    "high": (6000, 12000),
    "air": (12000, 20000),
}

_MONO_DEFAULTS = {
    "ms_ratio": 0,
    "correlation": 1.0,
    "band_ms_ratio": {name: 0.0 for name in _BANDS},
}


def _ms_ratio(left: np.ndarray, right: np.ndarray) -> float:
    mid = (left + right) / 2
    side = (left - right) / 2
    mid_rms = np.sqrt(np.mean(mid**2))
    side_rms = np.sqrt(np.mean(side**2))
    if mid_rms == 0:
        return 0.0
    return float(side_rms / mid_rms)


def _bandpass(signal: np.ndarray, lo: float, hi: float, sr: int) -> np.ndarray:
    nyquist = sr / 2
    low = max(lo / nyquist, 1e-6)
    high = min(hi / nyquist, 1.0 - 1e-6)
    if low >= high:
        return np.zeros_like(signal)
    sos = butter(4, [low, high], btype="band", output="sos")
    return sosfilt(sos, signal)


def extract_stereo(y: np.ndarray, sr: int) -> dict:
    # librosa format: 1D mono or (channels, samples)
    if y.ndim == 1:
        return dict(_MONO_DEFAULTS)

    left, right = y[0], y[1]

    ms = _ms_ratio(left, right)

    # Correlation
    if np.std(left) == 0 or np.std(right) == 0:
        corr = 1.0
    else:
        corr = float(np.corrcoef(left, right)[0, 1])

    # Per-band M/S ratio
    band_ms = {}
    for name, (lo, hi) in _BANDS.items():
        l_band = _bandpass(left, lo, hi, sr)
        r_band = _bandpass(right, lo, hi, sr)
        band_ms[name] = _ms_ratio(l_band, r_band)

    return {
        "ms_ratio": ms,
        "correlation": corr,
        "band_ms_ratio": band_ms,
    }
