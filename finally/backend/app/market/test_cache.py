"""Tests for the shared in-memory PriceCache."""

from __future__ import annotations

from app.market.cache import PriceCache


def test_cache_update_and_get() -> None:
    cache = PriceCache()
    quote = cache.update("AAPL", 190.0)
    assert quote["ticker"] == "AAPL"
    assert quote["price"] == 190.0
    got = cache.get("AAPL")
    assert got is not None
    assert got["price"] == 190.0


def test_cache_get_missing_returns_none() -> None:
    cache = PriceCache()
    assert cache.get("UNKNOWN") is None


def test_cache_all_returns_every_tracked_ticker() -> None:
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    cache.update("MSFT", 420.0)
    all_quotes = cache.all()
    assert set(all_quotes) == {"AAPL", "MSFT"}
    assert all_quotes["MSFT"]["price"] == 420.0


def test_cache_direction_up_down_flat() -> None:
    cache = PriceCache()
    q1 = cache.update("AAPL", 100.0)
    assert q1["previous_price"] == 100.0
    assert q1["direction"] == "flat"

    q2 = cache.update("AAPL", 105.0)
    assert q2["previous_price"] == 100.0
    assert q2["change"] == 5.0
    assert q2["direction"] == "up"
    assert q2["change_percent"] > 0

    q3 = cache.update("AAPL", 100.0)
    assert q3["previous_price"] == 105.0
    assert q3["direction"] == "down"


def test_cache_second_update_shifts_previous_price() -> None:
    cache = PriceCache()
    cache.update("AAPL", 100.0)
    quote = cache.update("AAPL", 110.0)
    assert quote["previous_price"] == 100.0
    assert quote["price"] == 110.0


def test_cache_quote_has_timestamp() -> None:
    cache = PriceCache()
    quote = cache.update("AAPL", 190.0)
    assert "timestamp" in quote
    assert quote["timestamp"] is not None