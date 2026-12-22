"""SSE price event streaming from a PriceCache."""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from app.market.cache import PriceCache

DEFAULT_STREAM_INTERVAL = 0.5


async def price_event_stream(
    cache: PriceCache,
    interval: float = DEFAULT_STREAM_INTERVAL,
) -> AsyncIterator[str]:
    """Yield SSE frames for every tracked ticker on a fixed cadence.

    Each tick emits both a named event (``event: price``) and an unnamed
    ``data:`` frame so that ``EventSource.onmessage`` and
    ``addEventListener("price", ...)`` both receive updates (Event Dispatch
    Compatibility Rule, docs/specs/market-data.md §5).
    """
    while True:
        quotes = cache.all()
        if not quotes:
            # Heartbeat comment keeps the SSE body flowing before quotes exist.
            yield ": keepalive\n\n"
        for quote in quotes.values():
            data = json.dumps(quote)
            yield f"event: price\ndata: {data}\n\n"
            yield f"data: {data}\n\n"
        await asyncio.sleep(interval)