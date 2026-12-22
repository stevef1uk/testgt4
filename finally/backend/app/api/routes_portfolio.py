"""Portfolio routes (docs/specs/api-contracts.md §1).

Implements exactly the canonical routes:

- ``GET  /api/portfolio``
- ``POST /api/portfolio/trade``
- ``GET  /api/portfolio/history``

The repository and price cache are required from the FastAPI app state
(``app.state.repo`` / ``app.state.cache``), wired at application startup.
No SQL and no trade math live here —
those are delegated to ``app.portfolio.repository`` / ``engine`` / ``snapshots``.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.api.schemas import (
    HistoryPoint,
    HistoryResponse,
    PortfolioPosition,
    PortfolioResponse,
    TradeRequest,
    TradeResponse,
)
from app.market.cache import PriceCache
from app.portfolio.engine import execute_trade
from app.portfolio.repository import PortfolioRepository
from app.portfolio.snapshots import compute_total_value, record_snapshot

router = APIRouter(prefix="/api", tags=["portfolio"])


# ----------------------------------------------------------------------
# dependency resolution (app state wiring, with lazy defaults)
# ----------------------------------------------------------------------
def _get_repo(request: Request) -> PortfolioRepository:
    state = request.app.state
    repo = getattr(state, "repository", None)
    if repo is None:
        repo = getattr(state, "repo", None)
    if repo is None:
        raise HTTPException(status_code=503, detail="portfolio storage unavailable")
    return repo


def _get_cache(request: Request) -> PriceCache:
    state = request.app.state
    cache = getattr(state, "price_cache", None)
    if cache is None:
        cache = getattr(state, "cache", None)
    if cache is None:
        raise HTTPException(status_code=503, detail="price cache unavailable")
    return cache


# ----------------------------------------------------------------------
# serialization helpers
# ----------------------------------------------------------------------
def _price_for(cache: PriceCache, ticker: str, fallback: float) -> float:
    quote = cache.get(ticker)
    if quote is not None:
        price = quote.get("price")
        if price is not None and price > 0:
            return float(price)
    return float(fallback)


def _build_positions(repo: PortfolioRepository, cache: PriceCache) -> list[PortfolioPosition]:
    entries: list[PortfolioPosition] = []
    for row in repo.list_positions():
        ticker = str(row["ticker"])
        quantity = float(row["quantity"])
        avg_cost = float(row["avg_cost"])
        current_price = _price_for(cache, ticker, avg_cost)
        unrealized_pnl = (current_price - avg_cost) * quantity
        change_percent = (
            ((current_price - avg_cost) / avg_cost * 100.0) if avg_cost else 0.0
        )
        entries.append(
            PortfolioPosition(
                ticker=ticker,
                quantity=quantity,
                avg_cost=avg_cost,
                current_price=current_price,
                unrealized_pnl=unrealized_pnl,
                change_percent=change_percent,
            )
        )
    return entries


# ----------------------------------------------------------------------
# routes
# ----------------------------------------------------------------------
@router.get("/portfolio", response_model=PortfolioResponse)
def get_portfolio(request: Request) -> PortfolioResponse:
    """Return cash balance, total value, unrealized P&L and positions."""
    repo = _get_repo(request)
    cache = _get_cache(request)

    positions = _build_positions(repo, cache)
    cash_balance = float(repo.get_cash_balance())
    total_value = compute_total_value(repo, cache)
    unrealized_pnl = sum(pos.unrealized_pnl for pos in positions)

    return PortfolioResponse(
        cash_balance=cash_balance,
        total_value=total_value,
        unrealized_pnl=unrealized_pnl,
        positions=positions,
    )


@router.post("/portfolio/trade", response_model=TradeResponse)
def post_trade(payload: TradeRequest, request: Request) -> TradeResponse:
    """Execute a market order at the cached price and record a snapshot."""
    repo = _get_repo(request)
    cache = _get_cache(request)

    result: Any = execute_trade(repo, cache, payload.ticker, payload.quantity, payload.side)
    if not result.ok:
        raise HTTPException(status_code=400, detail=result.error or "Trade rejected")

    total_value = record_snapshot(repo, cache)

    return TradeResponse(
        ticker=result.ticker,
        side=result.side,
        quantity=float(result.quantity),
        price=float(result.price),
        status="filled",
        cash_balance=float(result.cash_balance) if result.cash_balance is not None else None,
        total_value=total_value,
    )


@router.get("/portfolio/history", response_model=HistoryResponse)
def get_history(request: Request) -> HistoryResponse:
    """Return timestamped portfolio value snapshots ordered chronologically."""
    repo = _get_repo(request)
    snapshots = [
        HistoryPoint(recorded_at=str(row["recorded_at"]), total_value=float(row["total_value"]))
        for row in repo.list_snapshots()
    ]
    return HistoryResponse(snapshots=snapshots)