"""End-to-end trading flow tests against the portfolio API.

Builds a minimal FastAPI app around the portfolio router with an isolated
temporary database and price cache, then covers buy/sell execution, cash
accounting, position updates and rejection paths.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes_portfolio import router as portfolio_router
from app.market.cache import PriceCache
from app.portfolio.repository import PortfolioRepository


@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "trading-flow.db")
    try:
        yield r
    finally:
        r.close()


@pytest.fixture()
def cache() -> PriceCache:
    c = PriceCache()
    c.update("AAPL", 100.0)
    c.update("MSFT", 200.0)
    c.update("NFLX", 300.0)
    return c


@pytest.fixture()
def client(repo: PortfolioRepository, cache: PriceCache) -> TestClient:
    app = FastAPI()
    app.include_router(portfolio_router)
    app.state.repo = repo
    app.state.cache = cache
    return TestClient(app)


def _portfolio(client: TestClient) -> dict:
    res = client.get("/api/portfolio")
    assert res.status_code == 200
    return res.json()


def _trade(client: TestClient, ticker: str, quantity: float, side: str):
    return client.post(
        "/api/portfolio/trade",
        json={"ticker": ticker, "quantity": quantity, "side": side},
    )


def test_buy_reduces_cash_and_creates_position(client: TestClient) -> None:
    before = _portfolio(client)

    res = _trade(client, "AAPL", 1, "buy")

    assert res.status_code == 200
    after = _portfolio(client)
    assert after["cash_balance"] < before["cash_balance"]
    tickers = [p["ticker"] for p in after["positions"]]
    assert "AAPL" in tickers


def test_sell_after_buy_returns_quantity_to_zero(client: TestClient) -> None:
    assert _trade(client, "MSFT", 2, "buy").status_code == 200

    res = _trade(client, "MSFT", 2, "sell")

    assert res.status_code == 200
    tickers = [p["ticker"] for p in _portfolio(client)["positions"]]
    assert "MSFT" not in tickers


def test_sell_without_position_is_rejected(client: TestClient) -> None:
    res = _trade(client, "NFLX", 1, "sell")

    assert res.status_code >= 400


def test_non_positive_quantity_is_rejected(client: TestClient) -> None:
    res = _trade(client, "AAPL", 0, "buy")

    assert res.status_code >= 400


def test_unaffordable_buy_is_rejected_and_cash_unchanged(client: TestClient) -> None:
    before = _portfolio(client)

    res = _trade(client, "AAPL", 10_000_000, "buy")

    assert res.status_code >= 400
    assert _portfolio(client)["cash_balance"] == before["cash_balance"]