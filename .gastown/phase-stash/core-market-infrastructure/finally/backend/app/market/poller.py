"""Background market task and 30-second portfolio snapshot loop helper."""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache

DEFAULT_SNAPSHOT_INTERVAL = 30.0


async def run_market_task(provider: MarketDataProvider, cache: PriceCache) -> None:
    """Drive ``provider`` into ``cache`` until cancelled.

    Starts the provider, then waits until the task is cancelled, at which point
    the provider is cleanly stopped. Works with any :class:`MarketDataProvider`
    implementation (simulator or Massive client).
    """
    await provider.start()
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        await provider.stop()
        raise


async def run_snapshot_task(
    record_snapshot: Callable[[Any, PriceCache], Awaitable[Any]],
    repo: Any,
    cache: PriceCache,
    interval: float = DEFAULT_SNAPSHOT_INTERVAL,
) -> None:
    """Call ``record_snapshot(repo, cache)`` every ``interval`` seconds."""
    try:
        while True:
            await asyncio.sleep(interval)
            try:
                await record_snapshot(repo, cache)
            except Exception:
                # A failed snapshot must not kill the loop.
                continue
    except asyncio.CancelledError:
        raise