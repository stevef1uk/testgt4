"""Tests for the SSE price event stream generator."""

from __future__ import annotations

import json

import pytest

from app.market.cache import PriceCache
from app.market.stream import price_event_stream


def _parse_frames(frames: list[str]) -> list[dict]:
    """Extract JSON payloads from SSE frames yield by the generator."""
    payloads = []
    for frame in frames:
        for line in frame.splitlines():
            if line.startswith("data:"):
                payloads.append(json.loads(line[len("data:"):].strip()))
    return payloads


@pytest.mark.anyio
async def test_stream_yields_named_and_unnamed_frames() -> None:
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    cache.update("MSFT", 420.0)
    gen = price_event_stream(cache, interval=0.01)
    frames: list[str] = []
    async for frame in gen:
        frames.append(frame)
        if len(frames) >= 4:
            break
    joined = "\n".join(frames)
    assert "event: price" in joined
    assert "data:" in joined


@pytest.mark.anyio
async def test_stream_payload_contains_required_keys() -> None:
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    gen = price_event_stream(cache, interval=0.01)
    frame = None
    async for f in gen:
        frame = f
        break
    assert frame is not None
    payloads = _parse_frames([frame])
    assert payloads
    payload = payloads[0]
    for key in (
        "ticker",
        "price",
        "previous_price",
        "change",
        "change_percent",
        "timestamp",
        "direction",
    ):
        assert key in payload
    assert payload["direction"] in {"up", "down", "flat"}