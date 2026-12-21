"""Tests for the Massive REST polling provider."""

from __future__ import annotations

import asyncio

import pytest

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache
from app.market.massive_client import MassiveProvider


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


def test_massive_provider_is_market_data_provider() -> None:
    provider = MassiveProvider(PriceCache(), api_key="test")
    assert isinstance(provider, MarketDataProvider)
    for name in ("start", "stop", "add_ticker", "remove_ticker"):
        assert callable(getattr(provider, name))


def test_default_poll_interval_free_tier_15s() -> None:
    provider = MassiveProvider(PriceCache(), api_key="test")
    assert provider.poll_interval == 15.0


def test_poll_once_updates_cache_from_rest_payload() -> None:
    cache = PriceCache()
    payload = {"ticker": "AAPL", "price": 191.5}
    provider = MassiveProvider(cache, api_key="test", session=_FakeSession(payload))
    provider.add_ticker("AAPL")
    provider.poll_once()
    quote = cache.get("AAPL")
    assert quote is not None
    assert quote["price"] == 191.5


def test_poll_once_handles_multi_ticker_payload() -> None:
    cache = PriceCache()
    payload = {"results": [{"t": "AAPL", "c": 190.0}, {"t": "MSFT", "c": 420.0}]}
    provider = MassiveProvider(cache, api_key="test", session=_FakeSession(payload))
    provider.add_ticker("AAPL")
    provider.add_ticker("MSFT")
    provider.poll_once()
    assert cache.get("AAPL")["price"] == 190.0
    assert cache.get("MSFT")["price"] == 420.0


def test_poll_once_handles_malformed_payload_without_raising() -> None:
    cache = PriceCache()
    provider = MassiveProvider(cache, api_key="test", session=_FakeSession({"unexpected": True}))
    provider.add_ticker("AAPL")
    # Should not raise.
    provider.poll_once()
    assert cache.get("AAPL") is None


def test_poll_once_handles_empty_payload_without_raising() -> None:
    cache = PriceCache()
    provider = MassiveProvider(cache, api_key="test", session=_FakeSession({}))
    provider.add_ticker("AAPL")
    provider.poll_once()
    assert cache.get("AAPL") is None


@pytest.mark.anyio
async def test_start_stop_polls_cache() -> None:
    cache = PriceCache()
    session = _FakeSession({"ticker": "AAPL", "price": 192.0})
    provider = MassiveProvider(cache, api_key="test", session=session, poll_interval=0.01)
    provider.add_ticker("AAPL")
    await provider.start()
    await asyncio.sleep(0.05)
    await provider.stop()
    quote = cache.get("AAPL")
    assert quote is not None
    assert quote["price"] == 192.0
    assert session.calls >= 1


def test_default_session_uses_declared_httpx_transport() -> None:
    provider = MassiveProvider(PriceCache(), api_key="test")
    session = provider._get_session()
    assert session is not None
    assert "httpx" in type(session).__module__
    session.close()


class _FailingSession:
    def get(self, url, params=None, timeout=None):
        raise RuntimeError("boom")


def test_transport_error_is_recorded_not_silently_swallowed() -> None:
    cache = PriceCache()
    provider = MassiveProvider(cache, api_key="test", session=_FailingSession())
    provider.add_ticker("AAPL")
    provider.poll_once()
    assert provider.last_error is not None
    assert "boom" in provider.last_error
    assert cache.get("AAPL") is None