"""API tests for the watchlist routes (``app.api.routes_watchlist``)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes_watchlist
from app.market.cache import PriceCache
from app.portfolio.repository import PortfolioRepository

SEEDED = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]


@pytest.fixture
def client(tmp_path: Path):
    repo = PortfolioRepository(tmp_path / "finally.db")
    cache = PriceCache()
    for i, ticker in enumerate(SEEDED):
        cache.update(ticker, 100.0 + i)

    app = FastAPI()
    app.include_router(routes_watchlist.router)
    app.state.repository = repo
    app.state.price_cache = cache
    try:
        yield TestClient(app)
    finally:
        repo.close()


def test_get_returns_seeded_tickers_with_prices(client: TestClient) -> None:
    resp = client.get("/api/watchlist")
    assert resp.status_code == 200
    body = resp.json()
    assert sorted(item["ticker"] for item in body) == sorted(SEEDED)
    for item in body:
        assert isinstance(item["price"], float)
        assert item["price"] > 0
        assert set(item) == {"ticker", "price", "previous_price", "change", "change_percent"}


def test_post_adds_ticker_and_returns_201(client: TestClient) -> None:
    resp = client.post("/api/watchlist", json={"ticker": "pypl"})
    assert resp.status_code == 201
    assert resp.json()["ticker"] == "PYPL"
    tickers = [item["ticker"] for item in client.get("/api/watchlist").json()]
    assert "PYPL" in tickers


def test_post_duplicate_returns_409(client: TestClient) -> None:
    resp = client.post("/api/watchlist", json={"ticker": "AAPL"})
    assert resp.status_code == 409


def test_post_rejects_empty_ticker(client: TestClient) -> None:
    resp = client.post("/api/watchlist", json={"ticker": "   "})
    assert resp.status_code == 422


def test_delete_removes_ticker(client: TestClient) -> None:
    resp = client.delete("/api/watchlist/AAPL")
    assert resp.status_code == 200
    assert resp.json() == {"ticker": "AAPL", "status": "removed"}
    tickers = [item["ticker"] for item in client.get("/api/watchlist").json()]
    assert "AAPL" not in tickers


def test_delete_unknown_ticker_returns_404(client: TestClient) -> None:
    resp = client.delete("/api/watchlist/ZZZZ")
    assert resp.status_code == 404