from db.database import Database


def save_features(db: Database, file_id: int, features: dict) -> None:
    """Save all extracted features to DB."""
    spectral = features.get("spectral")
    if spectral and "bands" in spectral:
        bands_data = [
            {
                "band_name": band_name,
                "freq_low_hz": band_info.get("freq_low_hz", 0),
                "freq_high_hz": band_info.get("freq_high_hz", 0),
                "energy_db": band_info.get("energy_db", 0),
                "peak_db": band_info.get("peak_db", 0),
            }
            for band_name, band_info in spectral["bands"].items()
        ]
        db.save_spectral_features(file_id, bands_data)

    dyn = features.get("dynamics")
    if dyn:
        db.save_dynamics_features(
            file_id,
            rms_db=dyn.get("rms_db"),
            peak_db=dyn.get("peak_db"),
            crest_factor_db=dyn.get("crest_factor_db"),
            dynamic_range_db=dyn.get("dynamic_range_db"),
        )

    for feat_type in ("loudness", "transients", "stereo"):
        feat_data = features.get(feat_type)
        if feat_data:
            db.save_audio_features(file_id, feat_type, feat_data)
