"""SSE price stream endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.market.cache import PriceCache
from app.market.stream import price_event_stream

router = APIRouter()


@router.get("/api/stream/prices")
async def stream_prices(request: Request) -> StreamingResponse:
    """Stream live price updates as Server-Sent Events."""
    state = request.app.state
    cache: PriceCache | None = getattr(state, "price_cache", None)
    if cache is None:
        cache = getattr(state, "cache")
    return StreamingResponse(
        price_event_stream(cache),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )