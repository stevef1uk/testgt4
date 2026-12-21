"""Shared in-memory price cache."""

from __future__ import annotations

import time
from typing import Any, Dict


def _direction(new_price: float, previous_price: float) -> str:
    if new_price > previous_price:
        return "up"
    if new_price < previous_price:
        return "down"
    return "flat"


class PriceCache:
    """In-memory store of the latest quote per ticker.

    A single background task (simulator or Massive poller) writes to this cache;
    SSE streams, portfolio valuation, trade execution and LLM context all read
    from it.
    """

    def __init__(self) -> None:
        self._quotes: Dict[str, Dict[str, Any]] = {}

    def update(self, ticker: str, price: float, timestamp: float | None = None) -> Dict[str, Any]:
        """Record a new price for ``ticker`` and return the resulting quote."""
        ticker = ticker.upper()
        existing = self._quotes.get(ticker)
        previous_price = existing["price"] if existing is not None else price
        change = price - previous_price
        change_percent = (change / previous_price * 100.0) if previous_price else 0.0
        quote: Dict[str, Any] = {
            "ticker": ticker,
            "price": price,
            "previous_price": previous_price,
            "change": change,
            "change_percent": change_percent,
            "direction": _direction(price, previous_price),
            "timestamp": timestamp if timestamp is not None else time.time(),
        }
        self._quotes[ticker] = quote
        return quote

    def get(self, ticker: str) -> Dict[str, Any] | None:
        """Return the latest quote for ``ticker`` or ``None`` if unknown."""
        return self._quotes.get(ticker.upper())

    def all(self) -> Dict[str, Dict[str, Any]]:
        """Return a shallow copy of every tracked ticker's latest quote."""
        return dict(self._quotes)