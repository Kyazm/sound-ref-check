"""Loudness (LUFS) feature extraction."""

import numpy as np
import pyloudnorm as pyln


def extract_loudness(y: np.ndarray, sr: int) -> dict:
    # librosa format: (channels, samples) or 1D mono
    # pyloudnorm expects: (samples,) or (samples, channels)
    if y.ndim == 2:
        data = y.T  # (channels, samples) -> (samples, channels)
    elif y.ndim == 1:
        data = y[:, np.newaxis]  # (samples,) -> (samples, 1)
    else:
        data = y

    meter = pyln.Meter(sr)

    # Integrated LUFS
    try:
        lufs_integrated = meter.integrated_loudness(data)
        if not np.isfinite(lufs_integrated):
            lufs_integrated = None
    except Exception:
        lufs_integrated = None

    # Short-term max (3s window, 1s hop)
    block_size = int(sr * 3)
    hop_size = int(sr * 1)
    if len(data) < block_size:
        lufs_short_term_max = None
    else:
        st_values = []
        for start in range(0, len(data) - block_size + 1, hop_size):
            block = data[start : start + block_size]
            try:
                val = meter.integrated_loudness(block)
                if np.isfinite(val):
                    st_values.append(val)
            except Exception:
                continue
        lufs_short_term_max = float(max(st_values)) if st_values else None

    return {
        "lufs_integrated": float(lufs_integrated) if lufs_integrated is not None else None,
        "lufs_short_term_max": lufs_short_term_max,
    }
