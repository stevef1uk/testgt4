"""Portfolio snapshot recorder (docs/specs/database-and-portfolio.md §4).

Computes ``total_value = cash_balance + sum(position.quantity * current_price)``
and writes it to ``portfolio_snapshots``. Called immediately after each
trade and by the 30-second periodic background task.

Reads state only through the repository and the shared price cache — no SQL
and no trade logic here.
"""

from __future__ import annotations

from typing import Any

from app.market.cache import PriceCache

RECORD_SNAPSHOT_VERSION = 1


def compute_total_value(repo: Any, cache: PriceCache) -> float:
    """Return the current portfolio value without persisting a snapshot.

    Positions whose ticker has no cached price contribute nothing to the
    valuation (they cannot be marked to market yet).
    """
    total = float(repo.get_cash_balance())
    for position in repo.list_positions():
        ticker = str(position["ticker"])
        quantity = float(position["quantity"])
        quote = cache.get(ticker)
        if quote is None:
            continue
        price = quote.get("price")
        if price is None:
            continue
        total += quantity * float(price)
    return total


def record_snapshot(repo: Any, cache: PriceCache) -> float:
    """Compute and persist a portfolio snapshot, returning its total value."""
    total_value = compute_total_value(repo, cache)
    repo.insert_snapshot(total_value)
    return total_value