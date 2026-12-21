"""Abstract market data provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class MarketDataProvider(ABC):
    """Abstract base class shared by all market data providers.

    Both the simulator and the Massive REST client implement this interface so
    that downstream components (price cache, poller, SSE stream) remain
    agnostic to the data source.
    """

    def __init__(self) -> None:
        self._tickers: set[str] = set()

    @property
    def tickers(self) -> set[str]:
        """The set of tickers currently being watched."""
        return self._tickers

    @abstractmethod
    async def start(self) -> None:
        """Start the provider (background tasks, HTTP client, etc.)."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop the provider and release any resources."""

    @abstractmethod
    def add_ticker(self, ticker: str) -> None:
        """Add a ticker to the watched set."""

    @abstractmethod
    def remove_ticker(self, ticker: str) -> None:
        """Remove a ticker from the watched set."""