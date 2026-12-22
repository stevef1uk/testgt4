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


def _position(client: TestClient, ticker: str) -> dict | None:
    for p in _portfolio(client)["positions"]:
        if p["ticker"] == ticker:
            return p
    return None


def _history_len(client: TestClient) -> int:
    res = client.get("/api/portfolio/history")
    assert res.status_code == 200
    return len(res.json()["snapshots"])


def test_buy_debits_exact_cost(client: TestClient) -> None:
    before_cash = _portfolio(client)["cash_balance"]

    assert _trade(client, "MSFT", 2, "buy").status_code == 200

    after = _portfolio(client)
    assert after["cash_balance"] == pytest.approx(before_cash - 2 * 200.0)
    pos = _position(client, "MSFT")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(2)
    assert pos["avg_cost"] == pytest.approx(200.0)


def test_repeat_buy_uses_weighted_average_cost(
    client: TestClient, cache: PriceCache
) -> None:
    assert _trade(client, "AAPL", 1, "buy").status_code == 200
    cache.update("AAPL", 150.0)

    assert _trade(client, "AAPL", 1, "buy").status_code == 200

    pos = _position(client, "AAPL")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(2)
    assert pos["avg_cost"] == pytest.approx(125.0)


def test_partial_sell_credits_exact_proceeds_and_keeps_avg_cost(
    client: TestClient,
) -> None:
    assert _trade(client, "MSFT", 2, "buy").status_code == 200
    before_cash = _portfolio(client)["cash_balance"]

    assert _trade(client, "MSFT", 1, "sell").status_code == 200

    after = _portfolio(client)
    assert after["cash_balance"] == pytest.approx(before_cash + 200.0)
    pos = _position(client, "MSFT")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(1)
    assert pos["avg_cost"] == pytest.approx(200.0)


def test_oversell_is_rejected_and_state_unchanged(client: TestClient) -> None:
    assert _trade(client, "NFLX", 1, "buy").status_code == 200
    before = _portfolio(client)

    res = _trade(client, "NFLX", 2, "sell")

    assert res.status_code == 400
    assert "detail" in res.json()
    after = _portfolio(client)
    assert after["cash_balance"] == pytest.approx(before["cash_balance"])
    pos = _position(client, "NFLX")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(1)


def test_each_successful_trade_appends_a_snapshot(client: TestClient) -> None:
    start = _history_len(client)

    assert _trade(client, "AAPL", 1, "buy").status_code == 200
    after_buy = _history_len(client)
    assert after_buy > start

    assert _trade(client, "AAPL", 1, "sell").status_code == 200
    assert _history_len(client) > after_buy