"""Unit tests for the MarketDataProvider abstract interface (fin-oma)."""

from __future__ import annotations

import asyncio

import pytest

from app.market.base import MarketDataProvider


class _FakeProvider(MarketDataProvider):
    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None

    def add_ticker(self, ticker: str) -> None:
        self._tickers.add(ticker.upper())

    def remove_ticker(self, ticker: str) -> None:
        self._tickers.discard(ticker.upper())


def test_provider_is_abstract() -> None:
    with pytest.raises(TypeError):
        MarketDataProvider()  # type: ignore[abstract]


def test_concrete_subclass_tracks_tickers() -> None:
    provider = _FakeProvider()
    assert provider.tickers == set()
    provider.add_ticker("aapl")
    assert provider.tickers == {"AAPL"}
    provider.remove_ticker("AAPL")
    assert provider.tickers == set()


def test_start_and_stop_are_awaitable() -> None:
    provider = _FakeProvider()
    asyncio.run(provider.start())
    asyncio.run(provider.stop())