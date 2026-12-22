"""Built-in Geometric Brownian Motion (GBM) price simulator."""

from __future__ import annotations

import asyncio
import math
import random
from typing import Dict

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache

DEFAULT_SEED_PRICES: Dict[str, float] = {
    "AAPL": 190.0,
    "GOOGL": 175.0,
    "MSFT": 420.0,
    "AMZN": 185.0,
    "TSLA": 250.0,
    "NVDA": 125.0,
    "META": 500.0,
    "JPM": 210.0,
    "V": 280.0,
    "NFLX": 680.0,
}

# Per-ticker drift and volatility (annualised-ish, tuned for ~500ms steps).
DEFAULT_DRIFT: Dict[str, float] = {t: 0.02 for t in DEFAULT_SEED_PRICES}
DEFAULT_VOLATILITY: Dict[str, float] = {t: 0.25 for t in DEFAULT_SEED_PRICES}

# Each simulator step represents this many seconds of simulated market time.
# Without it, a 500ms wall-clock step would be a ~6e-9 slice of a trading year
# and would never move a cent at 2-decimal display precision.
SIMULATED_STEP_SECONDS = 60.0
TRADING_YEAR_SECONDS = 252.0 * 6.5 * 3600.0

# Correlated groups: tickers in the same group share a common market factor.
TECH_GROUP = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "NFLX"}


class SimulatorProvider(MarketDataProvider):
    """GBM simulator that writes prices into a shared :class:`PriceCache`."""

    def __init__(
        self,
        cache: PriceCache,
        interval: float = 0.5,
        seed: int | None = None,
        correlation: float = 0.6,
        event_probability: float = 0.01,
    ) -> None:
        super().__init__()
        self._cache = cache
        self._interval = interval
        self._rng = random.Random(seed)
        self._correlation = correlation
        self._event_probability = event_probability
        self._prices: Dict[str, float] = {}
        self._drift: Dict[str, float] = dict(DEFAULT_DRIFT)
        self._volatility: Dict[str, float] = dict(DEFAULT_VOLATILITY)
        self._task: asyncio.Task[None] | None = None
        self._running = False

    # -- provider interface -------------------------------------------------
    def add_ticker(self, ticker: str) -> None:
        t = ticker.upper()
        self._tickers.add(t)
        if t not in self._prices:
            self._prices[t] = DEFAULT_SEED_PRICES.get(t, 100.0)
        self._drift.setdefault(t, 0.02)
        self._volatility.setdefault(t, 0.25)

    def remove_ticker(self, ticker: str) -> None:
        t = ticker.upper()
        self._tickers.discard(t)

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

    # -- simulation ---------------------------------------------------------
    async def _run(self) -> None:
        try:
            while self._running:
                self.step()
                await asyncio.sleep(self._interval)
        except asyncio.CancelledError:
            return

    def step(self) -> None:
        """Advance every watched ticker by one GBM step."""
        market_shock = self._rng.gauss(0.0, 1.0)
        dt = SIMULATED_STEP_SECONDS / TRADING_YEAR_SECONDS  # fraction of a trading year
        sqrt_dt = math.sqrt(dt)
        for ticker in list(self._tickers):
            price = self._prices.get(ticker, DEFAULT_SEED_PRICES.get(ticker, 100.0))
            drift = self._drift.get(ticker, 0.02)
            vol = self._volatility.get(ticker, 0.25)
            # Correlated component for tech group, idiosyncratic otherwise.
            factor = self._correlation if ticker in TECH_GROUP else 0.0
            idiosyncratic = self._rng.gauss(0.0, 1.0)
            shock = factor * market_shock + math.sqrt(max(0.0, 1.0 - factor * factor)) * idiosyncratic
            new_price = price * math.exp((drift - 0.5 * vol * vol) * dt + vol * sqrt_dt * shock)
            # Occasional sudden 2-5% event move.
            if self._rng.random() < self._event_probability:
                direction = 1 if self._rng.random() < 0.5 else -1
                magnitude = self._rng.uniform(0.02, 0.05)
                new_price *= 1.0 + direction * magnitude
            new_price = max(new_price, 0.01)
            self._prices[ticker] = new_price
            self._cache.update(ticker, round(new_price, 2))