"""Spectral feature extraction."""

import librosa
import numpy as np

_BANDS = {
    "sub": (20, 60),
    "low": (60, 200),
    "low_mid": (200, 500),
    "mid": (500, 2000),
    "high_mid": (2000, 6000),
    "high": (6000, 12000),
    "air": (12000, 20000),
}


def _to_db(value: float) -> float | None:
    if value <= 0:
        return None
    return float(20 * np.log10(value))


def extract_spectral(y: np.ndarray, sr: int) -> dict:

    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)

    S = np.abs(librosa.stft(y))
    freqs = librosa.fft_frequencies(sr=sr)

    bands = {}
    for name, (lo, hi) in _BANDS.items():
        mask = (freqs >= lo) & (freqs < hi)
        if not mask.any():
            bands[name] = {"energy_db": None, "peak_db": None}
            continue
        band_mag = S[mask, :]
        rms = np.sqrt(np.mean(band_mag**2))
        peak = np.max(band_mag)
        bands[name] = {
            "energy_db": _to_db(rms),
            "peak_db": _to_db(peak),
        }

    return {
        "centroid_hz": float(np.mean(centroid)),
        "rolloff_hz": float(np.mean(rolloff)),
        "bands": bands,
    }
