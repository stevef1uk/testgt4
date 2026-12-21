"""Tests for the built-in GBM simulator provider."""

from __future__ import annotations

import pytest

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache
from app.market.simulator import DEFAULT_SEED_PRICES, SimulatorProvider


def test_simulator_is_market_data_provider() -> None:
    provider = SimulatorProvider(PriceCache())
    assert isinstance(provider, MarketDataProvider)
    for name in ("start", "stop", "add_ticker", "remove_ticker"):
        assert callable(getattr(provider, name))


def test_default_seed_prices_realistic() -> None:
    assert 170 < DEFAULT_SEED_PRICES["AAPL"] < 210
    assert 150 < DEFAULT_SEED_PRICES["GOOGL"] < 200
    assert set(DEFAULT_SEED_PRICES) == {
        "AAPL", "GOOGL", "MSFT", "AMZN", "TSLA",
        "NVDA", "META", "JPM", "V", "NFLX",
    }


def test_simulator_populates_cache_with_positive_prices() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache)
    provider.add_ticker("AAPL")
    provider.step()
    quote = cache.get("AAPL")
    assert quote is not None
    assert quote["price"] > 0


@pytest.mark.anyio
async def test_simulator_start_stop_updates_cache() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, interval=0.01)
    provider.add_ticker("MSFT")
    await provider.start()
    import asyncio
    await asyncio.sleep(0.05)
    await provider.stop()
    quote = cache.get("MSFT")
    assert quote is not None
    assert quote["price"] > 0


def test_add_remove_ticker_updates_universe() -> None:
    provider = SimulatorProvider(PriceCache())
    provider.add_ticker("TSLA")
    assert "TSLA" in provider.tickers
    provider.remove_ticker("TSLA")
    assert "TSLA" not in provider.tickers


def test_prices_change_over_successive_steps() -> None:
    cache = PriceCache()
    provider = SimulatorProvider(cache, seed=12345)
    provider.add_ticker("NVDA")
    prices = []
    for _ in range(10):
        provider.step()
        prices.append(cache.get("NVDA")["price"])
    assert len(set(prices)) > 1
    assert all(p > 0 for p in prices)