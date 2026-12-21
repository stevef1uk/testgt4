"""Tests for the MarketDataProvider abstract base class."""

from __future__ import annotations

import pytest

from app.market.base import MarketDataProvider


class _ConcreteProvider(MarketDataProvider):
    def __init__(self) -> None:
        super().__init__()
        self.started = False
        self.stopped = False

    async def start(self) -> None:
        self.started = True

    async def stop(self) -> None:
        self.stopped = True

    def add_ticker(self, ticker: str) -> None:
        self._tickers.add(ticker.upper())

    def remove_ticker(self, ticker: str) -> None:
        self._tickers.discard(ticker.upper())


def test_market_data_provider_is_abstract() -> None:
    with pytest.raises(TypeError):
        MarketDataProvider()  # type: ignore[abstract]


def test_concrete_provider_can_be_instantiated() -> None:
    provider = _ConcreteProvider()
    assert isinstance(provider, MarketDataProvider)
    assert provider.tickers == set()


def test_add_and_remove_ticker_track_watched_set() -> None:
    provider = _ConcreteProvider()
    provider.add_ticker("aapl")
    provider.add_ticker("msft")
    assert provider.tickers == {"AAPL", "MSFT"}
    provider.remove_ticker("AAPL")
    assert provider.tickers == {"MSFT"}


@pytest.mark.anyio
async def test_abstract_methods_exposed() -> None:
    for name in ("start", "stop", "add_ticker", "remove_ticker"):
        assert hasattr(MarketDataProvider, name)
    provider = _ConcreteProvider()
    await provider.start()
    await provider.stop()
    assert provider.started
    assert provider.stopped