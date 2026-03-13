"""Transient / onset feature extraction."""

import librosa
import numpy as np


def extract_transients(y: np.ndarray, sr: int) -> dict:

    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    onsets = librosa.onset.onset_detect(y=y, sr=sr, onset_envelope=onset_env, units="time")

    onset_times = [float(t) for t in onsets]
    mean_strength = float(np.mean(onset_env)) if len(onset_env) > 0 else 0.0

    return {
        "onset_count": len(onset_times),
        "onset_times_sec": onset_times,
        "mean_onset_strength": mean_strength,
    }
