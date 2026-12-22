"""FastAPI application entrypoint for FinAlly (phase 1: project foundation)."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api import router


def _record_baseline_snapshot(db_path: Path) -> None:
    """Persist a portfolio snapshot so the P&L history has a starting point.

    Imports are deferred so importing app.main loads no db/market/portfolio module.
    """
    from app.market.cache import PriceCache
    from app.portfolio.repository import PortfolioRepository
    from app.portfolio.snapshots import record_snapshot

    repo = PortfolioRepository(db_path)
    try:
        record_snapshot(repo, PriceCache())
    finally:
        repo.close()


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialise the SQLite schema and record a baseline portfolio snapshot.

    Market wiring (PriceCache population, provider selection, background
    market task) is owned by core-market-infrastructure; the baseline snapshot
    here uses an empty cache so it values cash only.
    """
    from app.db.connection import default_db_path, init_db
    from app.market.cache import PriceCache
    from app.portfolio.repository import PortfolioRepository

    db_path = default_db_path()
    init_db(db_path)
    _record_baseline_snapshot(db_path)
    app.state.repository = PortfolioRepository(db_path)
    app.state.price_cache = PriceCache()
    try:
        yield
    finally:
        app.state.repository.close()


def _resolve_frontend_out_dir() -> Path:
    """Resolve the frontend static export directory from the environment."""
    env_value = os.environ.get("FRONTEND_OUT_DIR")
    if env_value:
        return Path(env_value).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / "frontend" / "out"


def create_app() -> FastAPI:
    """Build the FastAPI application for the project-foundation phase.

    Phase-1 wiring only: register the API router and serve the static
    frontend export. Later phases amend this factory with lazy imports for
    database initialisation, market providers and background tasks.
    """
    app = FastAPI(title="FinAlly", version="0.1.0", lifespan=_lifespan)

    # Register API routes first so the static mount never shadows them.
    app.include_router(router)

    frontend_out_dir = _resolve_frontend_out_dir()

    @app.get("/", response_class=HTMLResponse, response_model=None)
    def index() -> Response:
        index_file = frontend_out_dir / "index.html"
        if not index_file.is_file():
            return HTMLResponse(
                status_code=503,
                content=(
                    "Frontend build not found at "
                    f"{index_file}. Run `npm run build` in finally/frontend "
                    "or set FRONTEND_OUT_DIR."
                ),
            )
        return FileResponse(index_file, media_type="text/html")

    # Mount remaining static assets (e.g. /_next/*) after all API routes and
    # the index route. check_dir=False so a missing build never blocks startup.
    app.mount(
        "/",
        StaticFiles(directory=str(frontend_out_dir), html=False, check_dir=False),
        name="frontend",
    )

    return app


app = create_app()