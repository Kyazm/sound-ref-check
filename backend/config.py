import os
from pathlib import Path
from dotenv import load_dotenv

# .env: プロジェクトルート or カレント
_project_root = Path(__file__).resolve().parent.parent
for candidate in [_project_root / ".env", Path.cwd() / ".env"]:
    if candidate.exists():
        load_dotenv(candidate)
        break

LLM_MODEL = os.getenv("LLM_MODEL", "openrouter/anthropic/claude-sonnet-4")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

# System prompts (mutable at runtime via settings API)
SYSTEM_PROMPT_MIX: str = ""
SYSTEM_PROMPT_TONE: str = ""
ACOUSTID_API_KEY = os.getenv("ACOUSTID_API_KEY", "")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(_project_root / "uploads")))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(_project_root / "mixteach.db")))
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200MB
ALLOWED_EXTENSIONS = {".wav", ".flac", ".mp3", ".aac", ".ogg", ".m4a"}
