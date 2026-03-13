"""MixTeach データベースモジュール - SQLite WALモード"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audio_files (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    format TEXT NOT NULL,
    sample_rate INTEGER NOT NULL,
    channels INTEGER NOT NULL,
    duration_sec REAL NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL,
    acoustid_score REAL,
    musicbrainz_id TEXT,
    track_title TEXT,
    artist_name TEXT,
    album_name TEXT,
    tags TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reference_backgrounds (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    genre_analysis TEXT,
    cultural_context TEXT,
    mix_characteristics TEXT,
    model_used TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS spectral_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    band_name TEXT NOT NULL,
    freq_low_hz REAL NOT NULL,
    freq_high_hz REAL NOT NULL,
    energy_db REAL NOT NULL,
    peak_db REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS dynamics_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    rms_db REAL,
    peak_db REAL,
    crest_factor_db REAL,
    dynamic_range_db REAL,
    lufs_integrated REAL,
    lufs_short_term_max REAL
);

CREATE TABLE IF NOT EXISTS audio_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    feature_type TEXT NOT NULL,
    data JSON NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_sessions (
    id INTEGER PRIMARY KEY,
    reference_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    input_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    status TEXT DEFAULT 'pending',
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS analysis_reports (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES analysis_sessions(id),
    report_text TEXT NOT NULL,
    features_diff JSON,
    eq_recommendations JSON,
    dynamics_recommendations JSON,
    overall_score INTEGER,
    model_used TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_audio_files_hash ON audio_files(file_hash);
CREATE INDEX IF NOT EXISTS idx_audio_files_role ON audio_files(role);
CREATE INDEX IF NOT EXISTS idx_spectral_features_file ON spectral_features(file_id);
CREATE INDEX IF NOT EXISTS idx_dynamics_features_file ON dynamics_features(file_id);
CREATE INDEX IF NOT EXISTS idx_audio_features_file ON audio_features(file_id);
CREATE INDEX IF NOT EXISTS idx_analysis_sessions_ref ON analysis_sessions(reference_file_id);
CREATE INDEX IF NOT EXISTS idx_analysis_sessions_inp ON analysis_sessions(input_file_id);
CREATE INDEX IF NOT EXISTS idx_analysis_reports_session ON analysis_reports(session_id);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES analysis_sessions(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);
"""

_MIGRATIONS = [
    "ALTER TABLE analysis_sessions ADD COLUMN ref_start_sec REAL",
    "ALTER TABLE analysis_sessions ADD COLUMN ref_end_sec REAL",
    "ALTER TABLE analysis_sessions ADD COLUMN input_start_sec REAL",
    "ALTER TABLE analysis_sessions ADD COLUMN input_end_sec REAL",
    "ALTER TABLE analysis_sessions ADD COLUMN analysis_mode TEXT DEFAULT 'mix'",
]


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row else None


def _deserialize_report(row: sqlite3.Row) -> dict:
    d = dict(row)
    for key in ("features_diff", "eq_recommendations", "dynamics_recommendations"):
        if d[key] is not None:
            d[key] = json.loads(d[key])
    return d


class Database:
    def __init__(self, db_path: str | Path):
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        for sql in _MIGRATIONS:
            try:
                self._conn.execute(sql)
            except sqlite3.OperationalError:
                pass  # Column already exists

    def close(self):
        self._conn.close()

    # --- audio_files ---

    def insert_audio_file(self, *, filename: str, filepath: str, format: str,
                          sample_rate: int, channels: int, duration_sec: float,
                          file_size_bytes: int, file_hash: str, role: str) -> int:
        cur = self._conn.execute(
            """INSERT INTO audio_files
               (filename, filepath, format, sample_rate, channels,
                duration_sec, file_size_bytes, file_hash, role)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (filename, filepath, format, sample_rate, channels,
             duration_sec, file_size_bytes, file_hash, role),
        )
        self._conn.commit()
        return cur.lastrowid

    def get_audio_file(self, file_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM audio_files WHERE id = ?", (file_id,)
        ).fetchone()
        return _row_to_dict(row)

    def get_audio_file_by_hash(self, file_hash: str) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM audio_files WHERE file_hash = ?", (file_hash,)
        ).fetchone()
        return _row_to_dict(row)

    def delete_audio_file(self, file_id: int) -> None:
        self._conn.execute("DELETE FROM spectral_features WHERE file_id = ?", (file_id,))
        self._conn.execute("DELETE FROM dynamics_features WHERE file_id = ?", (file_id,))
        self._conn.execute("DELETE FROM audio_features WHERE file_id = ?", (file_id,))
        self._conn.execute("DELETE FROM reference_backgrounds WHERE file_id = ?", (file_id,))
        self._conn.execute("DELETE FROM audio_files WHERE id = ?", (file_id,))
        self._conn.commit()

    def list_references(self, *, page: int = 1, per_page: int = 20) -> dict:
        total = self._conn.execute(
            "SELECT COUNT(*) FROM audio_files WHERE role = 'reference'"
        ).fetchone()[0]
        offset = (page - 1) * per_page
        rows = self._conn.execute(
            "SELECT * FROM audio_files WHERE role = 'reference' ORDER BY id LIMIT ? OFFSET ?",
            (per_page, offset),
        ).fetchall()
        return {"items": [dict(r) for r in rows], "total": total}

    def update_audio_file_metadata(self, file_id: int, **kwargs) -> None:
        allowed = {"track_title", "artist_name", "album_name", "tags",
                    "acoustid_score", "musicbrainz_id"}
        fields = {k: v for k, v in kwargs.items() if k in allowed}
        if not fields:
            return
        sets = ", ".join(f"{k} = ?" for k in fields)
        self._conn.execute(
            f"UPDATE audio_files SET {sets} WHERE id = ?",
            (*fields.values(), file_id),
        )
        self._conn.commit()

    # --- analysis_sessions ---

    def create_session(self, reference_file_id: int, input_file_id: int,
                       ref_start_sec: float | None = None,
                       ref_end_sec: float | None = None,
                       input_start_sec: float | None = None,
                       input_end_sec: float | None = None,
                       analysis_mode: str = "mix") -> int:
        cur = self._conn.execute(
            """INSERT INTO analysis_sessions
               (reference_file_id, input_file_id,
                ref_start_sec, ref_end_sec, input_start_sec, input_end_sec,
                analysis_mode)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (reference_file_id, input_file_id,
             ref_start_sec, ref_end_sec, input_start_sec, input_end_sec,
             analysis_mode),
        )
        self._conn.commit()
        return cur.lastrowid

    def get_session(self, session_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM analysis_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return _row_to_dict(row)

    def update_session_status(self, session_id: int, status: str) -> None:
        completed_at = datetime.now(timezone.utc).isoformat() if status == "completed" else None
        self._conn.execute(
            "UPDATE analysis_sessions SET status = ?, completed_at = ? WHERE id = ?",
            (status, completed_at, session_id),
        )
        self._conn.commit()

    # --- analysis_reports ---

    def save_report(self, session_id: int, *, report_text: str,
                    features_diff: dict | None = None, overall_score: int | None = None,
                    model_used: str | None = None,
                    eq_recommendations: dict | None = None,
                    dynamics_recommendations: dict | None = None) -> int:
        cur = self._conn.execute(
            """INSERT INTO analysis_reports
               (session_id, report_text, features_diff, eq_recommendations,
                dynamics_recommendations, overall_score, model_used)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (session_id, report_text,
             json.dumps(features_diff) if features_diff is not None else None,
             json.dumps(eq_recommendations) if eq_recommendations is not None else None,
             json.dumps(dynamics_recommendations) if dynamics_recommendations is not None else None,
             overall_score, model_used),
        )
        self._conn.commit()
        return cur.lastrowid

    def get_report_by_session(self, session_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM analysis_reports WHERE session_id = ?", (session_id,)
        ).fetchone()
        if not row:
            return None
        return _deserialize_report(row)

    def list_reports(self, *, page: int = 1, per_page: int = 20) -> dict:
        total = self._conn.execute(
            "SELECT COUNT(*) FROM analysis_reports"
        ).fetchone()[0]
        offset = (page - 1) * per_page
        rows = self._conn.execute(
            """SELECT ar.*,
                      ref.track_title AS reference_title,
                      ref.filename AS reference_filename,
                      inp.track_title AS input_title,
                      inp.filename AS input_filename,
                      s.analysis_mode
               FROM analysis_reports ar
               JOIN analysis_sessions s ON s.id = ar.session_id
               LEFT JOIN audio_files ref ON ref.id = s.reference_file_id
               LEFT JOIN audio_files inp ON inp.id = s.input_file_id
               ORDER BY ar.id DESC LIMIT ? OFFSET ?""",
            (per_page, offset),
        ).fetchall()
        items = []
        for r in rows:
            d = _deserialize_report(r)
            d["reference_title"] = r["reference_title"]
            d["reference_filename"] = r["reference_filename"]
            d["input_title"] = r["input_title"]
            d["input_filename"] = r["input_filename"]
            d["analysis_mode"] = r["analysis_mode"] or "mix"
            items.append(d)
        return {"items": items, "total": total}

    def get_report(self, report_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM analysis_reports WHERE id = ?", (report_id,)
        ).fetchone()
        if not row:
            return None
        return _deserialize_report(row)

    def delete_report(self, report_id: int) -> bool:
        """Delete a report and its associated session and chat messages."""
        report = self.get_report(report_id)
        if not report:
            return False
        session_id = report["session_id"]
        self._conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        self._conn.execute("DELETE FROM analysis_reports WHERE id = ?", (report_id,))
        self._conn.execute("DELETE FROM analysis_sessions WHERE id = ?", (session_id,))
        self._conn.commit()
        return True

    # --- spectral_features ---

    def save_spectral_features(self, file_id: int, bands: list[dict]) -> None:
        self._conn.execute("DELETE FROM spectral_features WHERE file_id = ?", (file_id,))
        self._conn.executemany(
            """INSERT INTO spectral_features
               (file_id, band_name, freq_low_hz, freq_high_hz, energy_db, peak_db)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [(file_id, b["band_name"], b["freq_low_hz"], b["freq_high_hz"],
              b["energy_db"], b["peak_db"]) for b in bands],
        )
        self._conn.commit()

    def get_spectral_features(self, file_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM spectral_features WHERE file_id = ?", (file_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    # --- dynamics_features ---

    def save_dynamics_features(self, file_id: int, *, rms_db: float | None = None,
                               peak_db: float | None = None,
                               crest_factor_db: float | None = None,
                               dynamic_range_db: float | None = None,
                               lufs_integrated: float | None = None,
                               lufs_short_term_max: float | None = None) -> None:
        self._conn.execute("DELETE FROM dynamics_features WHERE file_id = ?", (file_id,))
        self._conn.execute(
            """INSERT INTO dynamics_features
               (file_id, rms_db, peak_db, crest_factor_db, dynamic_range_db,
                lufs_integrated, lufs_short_term_max)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (file_id, rms_db, peak_db, crest_factor_db, dynamic_range_db,
             lufs_integrated, lufs_short_term_max),
        )
        self._conn.commit()

    def get_dynamics_features(self, file_id: int) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM dynamics_features WHERE file_id = ?", (file_id,)
        ).fetchone()
        return _row_to_dict(row)

    # --- audio_features (generic) ---

    def save_audio_features(self, file_id: int, feature_type: str, data: dict) -> None:
        self._conn.execute(
            """INSERT INTO audio_features (file_id, feature_type, data)
               VALUES (?, ?, ?)""",
            (file_id, feature_type, json.dumps(data)),
        )
        self._conn.commit()

    # --- chat_messages ---

    def save_chat_message(self, session_id: int, role: str, content: str) -> int:
        cur = self._conn.execute(
            """INSERT INTO chat_messages (session_id, role, content)
               VALUES (?, ?, ?)""",
            (session_id, role, content),
        )
        self._conn.commit()
        return cur.lastrowid

    def get_chat_messages(self, session_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_audio_features(self, file_id: int, feature_type: str | None = None) -> list[dict]:
        if feature_type:
            rows = self._conn.execute(
                "SELECT * FROM audio_features WHERE file_id = ? AND feature_type = ?",
                (file_id, feature_type),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM audio_features WHERE file_id = ?", (file_id,)
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["data"] = json.loads(d["data"])
            result.append(d)
        return result
