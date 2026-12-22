"""Market data package public exports.

Lazily re-exports the package's public symbols so that importing ``app.market``
does not pull in DB or portfolio modules.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from app.market.base import MarketDataProvider
from app.market.cache import PriceCache
from app.market.massive_client import MassiveProvider
from app.market.poller import run_market_task, run_snapshot_task
from app.market.simulator import SimulatorProvider
from app.market.stream import price_event_stream

def select_provider(
    cache: PriceCache,
    env: Mapping[str, str] | None = None,
) -> MarketDataProvider:
    """Choose the market data source from ``MASSIVE_API_KEY``.

    A non-empty key selects :class:`MassiveProvider`; an unset or empty key
    selects :class:`SimulatorProvider`.
    """
    source: Mapping[str, str] = os.environ if env is None else env
    api_key = (source.get("MASSIVE_API_KEY") or "").strip()
    if api_key:
        return MassiveProvider(cache, api_key=api_key)
    return SimulatorProvider(cache)


__all__ = [
    "select_provider",
    "MarketDataProvider",
    "PriceCache",
    "SimulatorProvider",
    "MassiveProvider",
    "price_event_stream",
    "run_market_task",
    "run_snapshot_task",
]