"""CreatorLab backend — Sprint 1.1: health + creator CRUD."""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api.creators import router as creators_router
from .api.character_development import router as character_development_router
from .api.checkpoint import router as checkpoint_router
from .api.competition import router as competition_router
from .api.emulator import router as emulator_router
from .api.episodes import router as episodes_router
from .api.experiments import router as experiments_router
from .api.qa import router as qa_router
from .api.selections import router as selections_router
from .api.simulation import router as simulation_router
from .api.simulation_scale import router as simulation_scale_router
from .api.strategy import router as strategy_router
from .api.youtube import router as youtube_router
from .core.database import Base, engine
from .models import creator as _creator_model  # noqa: F401  (register tables)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    from .core.scheduler import start_scheduler

    start_scheduler()
    yield


app = FastAPI(title="CreatorLab", version="0.1.1", lifespan=lifespan)
# Dev UI (Vite :5173) and packaged UI call the API cross-origin with JSON
# content-type, which preflights; without this every UI call failed 405.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8001",
        "http://127.0.0.1:8001",
    ],
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(creators_router)
app.include_router(character_development_router)
app.include_router(checkpoint_router)
app.include_router(competition_router)
app.include_router(emulator_router)
app.include_router(episodes_router)
app.include_router(experiments_router)
app.include_router(qa_router)
app.include_router(selections_router)
app.include_router(simulation_router)
app.include_router(simulation_scale_router)
app.include_router(strategy_router)
app.include_router(youtube_router)

# Dev-only media serving so rendered artifacts are previewable in the UI.
Path("media/generated").mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory="media"), name="media")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "creatorlab", "version": "0.1.1"}


def _resolve_frontend_dist() -> Path | None:
    """Locate the built SPA (packaged exe sets CREATORLAB_FRONTEND_DIST)."""
    candidates: list[Path] = []
    env_dist = os.environ.get("CREATORLAB_FRONTEND_DIST")
    if env_dist:
        candidates.append(Path(env_dist))
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "frontend" / "dist")
    candidates.append(Path(__file__).resolve().parent.parent.parent / "frontend" / "dist")
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate
    return None


# Packaged mode (Sprint 26.8): one process serves the built frontend.
# Opt-in via CREATORLAB_SERVE_UI=1 so dev (Vite on :5173) is unaffected.
_FRONTEND_DIST = (
    _resolve_frontend_dist() if os.environ.get("CREATORLAB_SERVE_UI") == "1" else None
)
if _FRONTEND_DIST is not None:
    _assets_dir = _FRONTEND_DIST / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=_assets_dir), name="frontend-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def _spa_fallback(path: str):
        if path.startswith(("api/", "media/", "health", "docs")) or path == "openapi.json":
            raise HTTPException(status_code=404, detail="not found")
        return FileResponse(_FRONTEND_DIST / "index.html")
