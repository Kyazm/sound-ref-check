from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from deps import get_db
from routers import upload, references, analyze, reports, settings, audio, chat


def create_app() -> FastAPI:
    app = FastAPI(title="MixTeach", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    app.include_router(upload.router, prefix="/api")
    app.include_router(references.router, prefix="/api")
    app.include_router(analyze.router, prefix="/api")
    app.include_router(reports.router, prefix="/api")
    app.include_router(settings.router, prefix="/api")
    app.include_router(audio.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")

    return app
