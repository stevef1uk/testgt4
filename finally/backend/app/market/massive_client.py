"""Massive REST API polling client (no GBM math)."""

from __future__ import annotations

import asyncio
from typing import Any, Dict

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache

DEFAULT_POLL_INTERVAL = 15.0  # free tier: 5 calls/min
DEFAULT_BASE_URL = "https://api.massive.com/v1"


class MassiveProvider(MarketDataProvider):
    """Polls the Massive REST API for the union of watched tickers."""

    def __init__(
        self,
        cache: PriceCache,
        api_key: str = "",
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        session: Any | None = None,
        base_url: str = DEFAULT_BASE_URL,
    ) -> None:
        super().__init__()
        self._cache = cache
        self._api_key = api_key
        self.poll_interval = poll_interval
        self._session = session
        self._base_url = base_url
        self._task: asyncio.Task[None] | None = None
        self._running = False

    # -- provider interface -------------------------------------------------
    def add_ticker(self, ticker: str) -> None:
        self._tickers.add(ticker.upper())

    def remove_ticker(self, ticker: str) -> None:
        self._tickers.discard(ticker.upper())

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None

    # -- polling ------------------------------------------------------------
    async def _run(self) -> None:
        try:
            while self._running:
                self.poll_once()
                await asyncio.sleep(self.poll_interval)
        except asyncio.CancelledError:
            return

    def _get_session(self) -> Any:
        if self._session is not None:
            return self._session
        try:
            import requests  # type: ignore

            self._session = requests.Session()
        except Exception:
            self._session = None
        return self._session

    def poll_once(self) -> None:
        """Poll once and write parsed prices into the cache. Never raises."""
        tickers = sorted(self._tickers)
        if not tickers:
            return
        session = self._get_session()
        if session is None:
            return
        url = f"{self._base_url}/quotes"
        params = {"tickers": ",".join(tickers), "apiKey": self._api_key}
        try:
            response = session.get(url, params=params, timeout=10)
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return
        self._parse_and_store(payload)

    def _parse_and_store(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        # Multi-ticker shape: {"results": [{"t": ..., "c": ...}, ...]}
        results = payload.get("results")
        if isinstance(results, list):
            for item in results:
                if isinstance(item, dict):
                    self._store_item(item)
            return
        # Single-ticker shape: {"ticker": ..., "price": ...} or {"t": ..., "c": ...}
        self._store_item(payload)

    def _store_item(self, item: Dict[str, Any]) -> None:
        ticker = item.get("ticker") or item.get("t") or item.get("symbol")
        price = item.get("price")
        if price is None:
            price = item.get("c")
        if price is None:
            price = item.get("last")
        if not ticker or price is None:
            return
        try:
            price_val = float(price)
        except (TypeError, ValueError):
            return
        if price_val <= 0:
            return
        self._cache.update(str(ticker), price_val)