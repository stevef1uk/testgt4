from fastapi import APIRouter

router = APIRouter()


@router.get("/api/health")
def health() -> dict[str, str]:
    """Read-only health check for Docker/deployment."""
    return {"status": "ok"}