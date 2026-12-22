"""Watchlist CRUD routes (``GET/POST /api/watchlist``, ``DELETE /api/watchlist/{ticker}``).

Dependencies are resolved from ``request.app.state``:
- ``repository``: ``app.portfolio.repository.PortfolioRepository``
- ``price_cache``: ``app.market.cache.PriceCache``
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.schemas import WatchlistAddRequest, WatchlistItem

router = APIRouter()


def get_repository(request: Request) -> Any:
    """Return the app-wide portfolio repository."""
    state = request.app.state
    repo = getattr(state, "repository", None)
    if repo is None:
        repo = getattr(state, "repo", None)
    return repo


def get_price_cache(request: Request) -> Any:
    """Return the app-wide shared price cache."""
    state = request.app.state
    cache = getattr(state, "price_cache", None)
    if cache is None:
        cache = getattr(state, "cache", None)
    return cache


def _to_item(ticker: str, cache: Any) -> WatchlistItem:
    quote = cache.get(ticker)
    if quote is None:
        return WatchlistItem(
            ticker=ticker,
            price=0.0,
            previous_price=0.0,
            change=0.0,
            change_percent=0.0,
        )
    return WatchlistItem(
        ticker=ticker,
        price=float(quote["price"]),
        previous_price=float(quote["previous_price"]),
        change=float(quote["change"]),
        change_percent=float(quote["change_percent"]),
    )


@router.get("/api/watchlist", response_model=list[WatchlistItem])
def list_watchlist(
    repo: Any = Depends(get_repository),
    cache: Any = Depends(get_price_cache),
) -> list[WatchlistItem]:
    """Return every watchlist ticker with its latest quote."""
    return [_to_item(row["ticker"], cache) for row in repo.list_watchlist()]


@router.post(
    "/api/watchlist",
    response_model=WatchlistItem,
    status_code=status.HTTP_201_CREATED,
)
def add_watchlist(
    payload: WatchlistAddRequest,
    repo: Any = Depends(get_repository),
    cache: Any = Depends(get_price_cache),
) -> WatchlistItem:
    """Add a ticker. Duplicate adds are rejected with 409."""
    ticker = payload.ticker
    existing = {row["ticker"] for row in repo.list_watchlist()}
    if ticker in existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{ticker} is already on the watchlist",
        )
    repo.add_watchlist(ticker)
    return _to_item(ticker, cache)


@router.delete("/api/watchlist/{ticker}")
def remove_watchlist(
    ticker: str,
    repo: Any = Depends(get_repository),
) -> dict[str, str]:
    """Remove a ticker from the watchlist. Unknown tickers return 404."""
    normalized = ticker.strip().upper()
    existing = {row["ticker"] for row in repo.list_watchlist()}
    if normalized not in existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{normalized} is not on the watchlist",
        )
    repo.remove_watchlist(normalized)
    return {"ticker": normalized, "status": "removed"}