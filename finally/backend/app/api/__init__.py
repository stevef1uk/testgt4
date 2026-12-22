from fastapi import APIRouter

from app.api.routes_watchlist import router as watchlist_router

router = APIRouter()
router.include_router(watchlist_router)


@router.get("/api/health")
def health() -> dict[str, str]:
    """Read-only health check for Docker/deployment."""
    return {"status": "ok"}