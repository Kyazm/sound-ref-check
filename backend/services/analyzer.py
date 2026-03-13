import logging

import librosa
import numpy as np
import pyloudnorm as pyln

from features import spectral, dynamics, loudness, transients, stereo

logger = logging.getLogger(__name__)

_BAND_LABELS = {
    "sub": "Sub (20-60Hz)",
    "low": "Low (60-200Hz)",
    "low_mid": "Low-Mid (200-500Hz)",
    "mid": "Mid (500Hz-2kHz)",
    "high_mid": "Hi-Mid (2-6kHz)",
    "high": "High (6-12kHz)",
    "air": "Air (12-20kHz)",
}


def load_audio(path, sr=44100, start_time=None, end_time=None):
    offset = start_time or 0.0
    duration = (end_time - offset) if end_time is not None else None
    y, sr = librosa.load(path, sr=sr, mono=False, offset=offset, duration=duration)
    return y, sr


def measure_lufs(path, sr=44100, start_time=None, end_time=None):
    """Measure integrated LUFS of an audio file."""
    y, sr = load_audio(path, sr=sr, start_time=start_time, end_time=end_time)
    if y.ndim == 2:
        data = y.T  # (channels, samples) -> (samples, channels)
    else:
        data = y[:, np.newaxis]
    meter = pyln.Meter(sr)
    try:
        lufs = meter.integrated_loudness(data)
        return float(lufs) if np.isfinite(lufs) else None
    except Exception:
        return None


def analyze_file(path, start_time=None, end_time=None, gain_db=None):
    y, sr = load_audio(path, start_time=start_time, end_time=end_time)

    if gain_db is not None:
        y = y * (10 ** (gain_db / 20))

    # Prepare mono version for extractors that need it
    if y.ndim == 2:
        y_mono = librosa.to_mono(y)
    else:
        y_mono = y

    extractors = {
        "spectral": (spectral.extract_spectral, y_mono),
        "dynamics": (dynamics.extract_dynamics, y_mono),
        "loudness": (loudness.extract_loudness, y),
        "transients": (transients.extract_transients, y_mono),
        "stereo": (stereo.extract_stereo, y),
    }

    results = {}
    for name, (func, audio) in extractors.items():
        try:
            results[name] = func(audio, sr)
        except Exception as e:
            logger.warning("Feature extraction failed for %s: %s", name, e)
            results[name] = None

    return results


def _spectral_diff(ref, inp):
    ref_bands = ref.get("spectral", {}).get("bands", {}) if ref.get("spectral") else {}
    inp_bands = inp.get("spectral", {}).get("bands", {}) if inp.get("spectral") else {}
    spectral_diff = []
    for band in ref_bands:
        ref_energy = ref_bands[band].get("energy_db")
        inp_energy = inp_bands.get(band, {}).get("energy_db")
        if ref_energy is not None and inp_energy is not None:
            d = inp_energy - ref_energy
        else:
            d = None
        spectral_diff.append({
            "band": _BAND_LABELS.get(band, band),
            "reference_db": ref_energy,
            "input_db": inp_energy,
            "diff_db": d,
        })
    return spectral_diff


def _dynamics_diff(ref, inp):
    ref_dyn = ref.get("dynamics") or {}
    inp_dyn = inp.get("dynamics") or {}
    dynamics_diff = {}
    for key in ("rms_db", "peak_db", "crest_factor_db", "dynamic_range_db"):
        r, i = ref_dyn.get(key), inp_dyn.get(key)
        dynamics_diff[key] = {"reference": r, "input": i, "diff": i - r if r is not None and i is not None else None}
    return dynamics_diff


def _loudness_diff(ref, inp):
    ref_loud = ref.get("loudness") or {}
    inp_loud = inp.get("loudness") or {}
    loudness_diff = {}
    for key in ("lufs_integrated", "lufs_short_term_max"):
        r, i = ref_loud.get(key), inp_loud.get(key)
        loudness_diff[key] = {"reference": r, "input": i, "diff": i - r if r is not None and i is not None else None}
    return loudness_diff


def _transients_diff(ref, inp):
    ref_trans = ref.get("transients") or {}
    inp_trans = inp.get("transients") or {}
    return {
        "onset_count": {
            "reference": ref_trans.get("onset_count"),
            "input": inp_trans.get("onset_count"),
        },
        "mean_onset_strength": {
            "reference": ref_trans.get("mean_onset_strength"),
            "input": inp_trans.get("mean_onset_strength"),
            "diff": (inp_trans.get("mean_onset_strength", 0) - ref_trans.get("mean_onset_strength", 0))
            if ref_trans.get("mean_onset_strength") is not None and inp_trans.get("mean_onset_strength") is not None
            else None,
        },
    }


def _stereo_diff(ref, inp):
    ref_st = ref.get("stereo") or {}
    inp_st = inp.get("stereo") or {}
    stereo_diff = {
        "ms_ratio": {
            "reference": ref_st.get("ms_ratio"),
            "input": inp_st.get("ms_ratio"),
            "diff": (inp_st.get("ms_ratio", 0) - ref_st.get("ms_ratio", 0))
            if ref_st.get("ms_ratio") is not None and inp_st.get("ms_ratio") is not None
            else None,
        },
        "correlation": {
            "reference": ref_st.get("correlation"),
            "input": inp_st.get("correlation"),
            "diff": (inp_st.get("correlation", 0) - ref_st.get("correlation", 0))
            if ref_st.get("correlation") is not None and inp_st.get("correlation") is not None
            else None,
        },
    }
    ref_band_ms = ref_st.get("band_ms_ratio") or {}
    inp_band_ms = inp_st.get("band_ms_ratio") or {}
    band_ms_diff = {}
    for band in ref_band_ms:
        r, i = ref_band_ms.get(band), inp_band_ms.get(band)
        label = _BAND_LABELS.get(band, band)
        band_ms_diff[label] = {"reference": r, "input": i, "diff": i - r if r is not None and i is not None else None}
    stereo_diff["band_ms_ratio"] = band_ms_diff
    return stereo_diff


def calculate_diff(ref, inp):
    diff = {}
    diff["spectral_diff"] = _spectral_diff(ref, inp)
    dynamics_diff = _dynamics_diff(ref, inp)
    diff["dynamics_diff"] = dynamics_diff
    # Keep legacy field
    diff["crest_factor_diff_db"] = dynamics_diff["crest_factor_db"]["diff"]
    diff["loudness_diff"] = _loudness_diff(ref, inp)
    diff["transients_diff"] = _transients_diff(ref, inp)
    diff["stereo_diff"] = _stereo_diff(ref, inp)
    return diff
