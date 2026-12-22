"""Market data unit tests: interface conformance, GBM, Massive parsing, cache, SSE, poller."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.market import (
    MarketDataProvider,
    MassiveProvider,
    PriceCache,
    SimulatorProvider,
    price_event_stream,
    run_market_task,
)
from app.market.simulator import DEFAULT_SEED_PRICES
from fastapi.testclient import TestClient

from app.main import create_app


# --- Interface conformance -------------------------------------------------

def test_market_data_provider_is_abstract() -> None:
    with pytest.raises(TypeError):
        MarketDataProvider()  # type: ignore[abstract]


def test_providers_subclass_market_data_provider() -> None:
    assert issubclass(SimulatorProvider, MarketDataProvider)
    assert issubclass(MassiveProvider, MarketDataProvider)


def test_providers_expose_interface_methods() -> None:
    for cls in (SimulatorProvider, MassiveProvider):
        for name in ("start", "stop", "add_ticker", "remove_ticker"):
            assert callable(getattr(cls, name))


# --- SSE route integration -------------------------------------------------

def test_stream_prices_route_returns_sse_frames(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import routes_stream

    async def _finite_stream(cache: PriceCache, interval: float = 0.5):  # type: ignore[no-untyped-def]
        # Bounded stand-in for the endless SSE generator: TestClient buffers the
        # full ASGI response, so an infinite stream would never return.
        for quote in cache.all().values():
            data = json.dumps(quote)
            yield f"event: price\ndata: {data}\n\n"
            yield f"data: {data}\n\n"

    monkeypatch.setattr(routes_stream, "price_event_stream", _finite_stream)
    app = create_app()
    with TestClient(app) as client:
        # Seed one quote so the stream has a frame to emit without waiting on ticks.
        app.state.price_cache.update("AAPL", 190.0)
        with client.stream("GET", "/api/stream/prices") as resp:
            assert resp.status_code == 200
            assert resp.headers["content-type"].startswith("text/event-stream")
            data_lines = []
            for line in resp.iter_lines():
                if line.startswith("data:"):
                    data_lines.append(line)
                    break
        payload = json.loads(data_lines[0][len("data:"):].strip())
        assert payload["ticker"] == "AAPL"
        assert payload["price"] == 190.0


# --- GBM simulator output --------------------------------------------------

def test_simulator_seed_prices_realistic() -> None:
    assert set(DEFAULT_SEED_PRICES) == {
        "AAPL", "GOOGL", "MSFT", "AMZN", "TSLA",
        "NVDA", "META", "JPM", "V", "NFLX",
    }
    assert 170 < DEFAULT_SEED_PRICES["AAPL"] < 210
    assert 150 < DEFAULT_SEED_PRICES["GOOGL"] < 200


def test_simulator_prices_positive_and_change() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, seed=7)
    provider.add_ticker("AAPL")
    prices = []
    for _ in range(20):
        provider.step()
        quote = cache.get("AAPL")
        assert quote is not None
        assert quote["price"] > 0
        prices.append(quote["price"])
    assert len(set(prices)) > 1


def test_simulator_reports_direction_and_percent() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, seed=11)
    provider.add_ticker("MSFT")
    for _ in range(5):
        provider.step()
    quote = cache.get("MSFT")
    assert quote is not None
    assert quote["direction"] in {"up", "down", "flat"}
    assert "change_percent" in quote
    assert "change" in quote


def test_simulator_event_moves_are_possible() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, seed=3, event_probability=1.0)
    provider.add_ticker("NVDA")
    provider.step()  # first write establishes baseline (previous == price)
    provider.step()  # second step applies the guaranteed 2-5% event move
    quote = cache.get("NVDA")
    assert quote is not None
    # With event_probability=1.0 every step applies a 2-5% move.
    assert quote["change_percent"] != 0.0
    assert 1.0 <= abs(quote["change_percent"]) <= 6.0


def test_simulator_add_remove_ticker() -> None:
    provider = SimulatorProvider(PriceCache())
    provider.add_ticker("TSLA")
    assert "TSLA" in provider.tickers
    provider.remove_ticker("TSLA")
    assert "TSLA" not in provider.tickers


# --- Massive REST response parsing ----------------------------------------

class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, payload):
        self._payload = payload
        self.calls = 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        return _FakeResponse(self._payload)


def test_massive_free_tier_default_interval() -> None:
    provider = MassiveProvider(PriceCache(), api_key="k")
    assert provider.poll_interval == 15.0


def test_massive_single_quote_parsing() -> None:
    cache = PriceCache()
    provider = MassiveProvider(
        cache, api_key="k", session=_FakeSession({"ticker": "AAPL", "price": 191.5})
    )
    provider.add_ticker("AAPL")
    provider.poll_once()
    quote = cache.get("AAPL")
    assert quote is not None
    assert quote["price"] == 191.5
    for key in (
        "previous_price",
        "change",
        "change_percent",
        "direction",
        "timestamp",
    ):
        assert key in quote


def test_massive_multi_ticker_parsing() -> None:
    cache = PriceCache()
    payload = {"results": [{"t": "AAPL", "c": 190.0}, {"t": "MSFT", "c": 420.0}]}
    provider = MassiveProvider(cache, api_key="k", session=_FakeSession(payload))
    provider.add_ticker("AAPL")
    provider.add_ticker("MSFT")
    provider.poll_once()
    assert cache.get("AAPL")["price"] == 190.0
    assert cache.get("MSFT")["price"] == 420.0


def test_massive_malformed_payload_does_not_crash() -> None:
    cache = PriceCache()
    provider = MassiveProvider(
        cache, api_key="k", session=_FakeSession({"unexpected": True})
    )
    provider.add_ticker("AAPL")
    provider.poll_once()
    assert cache.get("AAPL") is None


def test_massive_empty_payload_does_not_crash() -> None:
    cache = PriceCache()
    provider = MassiveProvider(cache, api_key="k", session=_FakeSession({}))
    provider.add_ticker("AAPL")
    provider.poll_once()
    assert cache.get("AAPL") is None


# --- PriceCache ------------------------------------------------------------

def test_cache_update_records_fields() -> None:
    cache = PriceCache()
    quote = cache.update("AAPL", 100.0)
    assert quote["price"] == 100.0
    assert quote["previous_price"] == 100.0
    assert quote["direction"] == "flat"
    assert "timestamp" in quote


def test_cache_direction_up_down_flat() -> None:
    cache = PriceCache()
    cache.update("AAPL", 100.0)
    up = cache.update("AAPL", 105.0)
    assert up["direction"] == "up"
    assert up["change"] == 5.0
    down = cache.update("AAPL", 100.0)
    assert down["direction"] == "down"
    flat = cache.update("AAPL", 100.0)
    assert flat["direction"] == "flat"


def test_cache_get_and_all() -> None:
    cache = PriceCache()
    assert cache.get("ZZZZ") is None
    cache.update("AAPL", 190.0)
    cache.update("MSFT", 420.0)
    assert cache.get("AAPL")["price"] == 190.0
    all_quotes = cache.all()
    assert set(all_quotes) == {"AAPL", "MSFT"}


# --- SSE stream ------------------------------------------------------------

def _frames_payloads(frames: list[str]) -> list[dict]:
    out = []
    for frame in frames:
        for line in frame.splitlines():
            if line.startswith("data:"):
                out.append(json.loads(line[len("data:"):].strip()))
    return out


@pytest.mark.anyio
async def test_sse_stream_yields_named_and_unnamed_frames() -> None:
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    gen = price_event_stream(cache, interval=0.01)
    frames: list[str] = []
    async for frame in gen:
        frames.append(frame)
        if len(frames) >= 2:
            break
    joined = "\n".join(frames)
    assert "event: price" in joined
    payloads = _frames_payloads(frames)
    assert payloads
    for key in (
        "ticker",
        "price",
        "previous_price",
        "change",
        "change_percent",
        "timestamp",
        "direction",
    ):
        assert key in payloads[0]
    assert payloads[0]["direction"] in {"up", "down", "flat"}


# --- Poller ----------------------------------------------------------------

@pytest.mark.anyio
async def test_poller_populates_cache_and_stops_cleanly() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, interval=0.01, seed=5)
    provider.add_ticker("AAPL")
    task = asyncio.create_task(run_market_task(provider, cache))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    quote = cache.get("AAPL")
    assert quote is not None
    assert quote["price"] > 0
    assert provider._task is None
    assert provider._running is False