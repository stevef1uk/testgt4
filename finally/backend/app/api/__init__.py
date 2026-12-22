from __future__ import annotations

from fastapi import APIRouter, FastAPI

router = APIRouter()


@router.get("/api/health")
def health() -> dict[str, str]:
    """Read-only health check for Docker/deployment."""
    return {"status": "ok"}


def include_routers(app: FastAPI) -> None:
    """Register the remaining API routers on ``app``.

    Imports are deferred so importing ``app.api`` (and ``app.main``) stays
    lightweight; this is invoked from the application lifespan at startup.
    """
    from starlette.routing import Mount

    from app.api import routes_chat, routes_portfolio, routes_stream, routes_watchlist

    app.include_router(routes_portfolio.router)
    app.include_router(routes_watchlist.router)
    app.include_router(routes_chat.router)
    app.include_router(routes_stream.router)

    # The catch-all static mount at "/" is registered at create_app() time, so
    # keep it last: otherwise it shadows the API routes added above.
    routes = app.router.routes
    mounts = [r for r in routes if isinstance(r, Mount)]
    if mounts:
        rest = [r for r in routes if not isinstance(r, Mount)]
        app.router.routes = rest + mounts