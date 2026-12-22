from fastapi import APIRouter

from app.api.routes_stream import router as stream_router

router = APIRouter()
router.include_router(stream_router)


@router.get("/api/health")
def health() -> dict[str, str]:
    """Read-only health check for Docker/deployment."""
    return {"status": "ok"}