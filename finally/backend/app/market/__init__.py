"""Market data package public exports.

Lazily re-exports the package's public symbols so that importing ``app.market``
does not pull in DB or portfolio modules.
"""

from __future__ import annotations

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache
from app.market.massive_client import MassiveProvider
from app.market.poller import run_market_task, run_snapshot_task
from app.market.simulator import SimulatorProvider
from app.market.stream import price_event_stream

__all__ = [
    "MarketDataProvider",
    "PriceCache",
    "SimulatorProvider",
    "MassiveProvider",
    "price_event_stream",
    "run_market_task",
    "run_snapshot_task",
]