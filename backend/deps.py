import config
from db.database import Database

_db: Database | None = None


def get_db() -> Database:
    global _db
    if _db is None:
        config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db = Database(config.DATABASE_PATH)
    return _db
