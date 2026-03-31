"""
SmartBatch API — FastAPI application entry point.

Run standalone:
    uvicorn backend.main:app --reload --port 8000

Or via the unified start script (see package.json "dev" script).
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles

from backend.database import init_db
from backend.routes import cook_plan, dishes, forecasts, impact, prep_list, waste
from backend.routes import ml, admin, menu

# Built frontend lives here when running in Docker
_DIST_DIR = Path(__file__).resolve().parent.parent / "dist"


def _use_by_alias_responses(app: FastAPI) -> None:
    """Configure all routes to serialize response models using aliases (camelCase)."""
    for route in app.routes:
        if isinstance(route, APIRoute) and route.response_model:
            route.response_model_by_alias = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — ensure DB tables exist
    init_db()
    yield


app = FastAPI(
    title="SmartBatch API",
    version="0.1.0",
    description="Backend for SmartBatch kitchen management — simulated services with ML-ready interfaces.",
    lifespan=lifespan,
)

# CORS — allow the Vite dev server through
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount route groups
app.include_router(dishes.router, prefix="/api")
app.include_router(forecasts.router, prefix="/api")
app.include_router(cook_plan.router, prefix="/api")
app.include_router(prep_list.router, prefix="/api")
app.include_router(waste.router, prefix="/api")
app.include_router(impact.router, prefix="/api")
app.include_router(ml.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(menu.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "smartbatch-api"}


# Serve built frontend in production (Docker)
if _DIST_DIR.is_dir():
    # Serve static assets (JS, CSS, images) at their exact paths
    app.mount("/assets", StaticFiles(directory=str(_DIST_DIR / "assets")), name="static-assets")

    # SPA catch-all: any non-API route returns index.html for client-side routing
    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        # If a real file exists in dist, serve it (e.g. favicon, manifest)
        file_path = _DIST_DIR / full_path
        if full_path and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(_DIST_DIR / "index.html")
