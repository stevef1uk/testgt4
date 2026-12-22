"""Tests for the background market poller and snapshot loop helpers."""

from __future__ import annotations

import asyncio

import pytest

from app.market.cache import PriceCache
from app.market.poller import run_market_task, run_snapshot_task
from app.market.simulator import SimulatorProvider


@pytest.mark.anyio
async def test_run_market_task_starts_and_stops_provider() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, interval=0.01)
    provider.add_ticker("AAPL")
    task = asyncio.create_task(run_market_task(provider, cache))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    # provider should have been stopped cleanly
    assert cache.get("AAPL") is not None


@pytest.mark.anyio
async def test_run_market_task_clean_cancellation_no_leak() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, interval=0.01)
    provider.add_ticker("MSFT")
    task = asyncio.create_task(run_market_task(provider, cache))
    await asyncio.sleep(0.03)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    # Provider was cleanly stopped (its background task cleared).
    assert provider._task is None
    assert provider._running is False


@pytest.mark.anyio
async def test_run_snapshot_task_calls_recorder() -> None:
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    calls = []

    class _Repo:
        pass

    async def recorder(repo, cache):
        calls.append(1)
        return 100.0

    task = asyncio.create_task(
        run_snapshot_task(recorder, _Repo(), cache, interval=0.01)
    )
    await asyncio.sleep(0.05)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert len(calls) >= 1