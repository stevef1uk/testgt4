"""API tests for the portfolio router (docs/specs/api-contracts.md §1–§2).

Exercises ``GET /api/portfolio``, ``POST /api/portfolio/trade`` and
``GET /api/portfolio/history`` through FastAPI ``TestClient`` with an isolated
temporary database and price cache per test.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes_portfolio import router as portfolio_router
from app.market.cache import PriceCache
from app.portfolio.repository import PortfolioRepository


# ----------------------------------------------------------------------
# fixtures
# ----------------------------------------------------------------------
@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "api-test.db")
    try:
        yield r
    finally:
        r.close()


@pytest.fixture()
def cache() -> PriceCache:
    c = PriceCache()
    c.update("AAPL", 100.0)
    c.update("MSFT", 200.0)
    return c


@pytest.fixture()
def client(repo: PortfolioRepository, cache: PriceCache) -> TestClient:
    app = FastAPI()
    app.include_router(portfolio_router)
    app.state.repo = repo
    app.state.cache = cache
    return TestClient(app)


# ----------------------------------------------------------------------
# canonical routes only
# ----------------------------------------------------------------------
def test_router_defines_exactly_the_canonical_routes() -> None:
    routes = {
        (method, route.path)
        for route in portfolio_router.routes
        for method in getattr(route, "methods", set())
    }
    assert routes == {
        ("GET", "/api/portfolio"),
        ("POST", "/api/portfolio/trade"),
        ("GET", "/api/portfolio/history"),
    }


# ----------------------------------------------------------------------
# GET /api/portfolio
# ----------------------------------------------------------------------
def test_get_portfolio_empty_state(client: TestClient) -> None:
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    body = resp.json()
    assert body["cash_balance"] == pytest.approx(10000.0)
    assert body["total_value"] == pytest.approx(10000.0)
    assert body["unrealized_pnl"] == pytest.approx(0.0)
    assert body["positions"] == []


def test_get_portfolio_marks_positions_to_market(
    client: TestClient, cache: PriceCache
) -> None:
    assert client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    ).status_code == 200
    cache.update("AAPL", 110.0)

    body = client.get("/api/portfolio").json()
    assert body["cash_balance"] == pytest.approx(9000.0)
    assert body["total_value"] == pytest.approx(9000.0 + 10 * 110.0)
    assert body["unrealized_pnl"] == pytest.approx(100.0)

    assert len(body["positions"]) == 1
    pos = body["positions"][0]
    assert pos["ticker"] == "AAPL"
    assert pos["quantity"] == pytest.approx(10)
    assert pos["avg_cost"] == pytest.approx(100.0)
    assert pos["current_price"] == pytest.approx(110.0)
    assert pos["unrealized_pnl"] == pytest.approx(100.0)
    assert pos["change_percent"] == pytest.approx(10.0)


# ----------------------------------------------------------------------
# POST /api/portfolio/trade
# ----------------------------------------------------------------------
def test_trade_buy_success_shape(client: TestClient, cache: PriceCache) -> None:
    resp = client.post(
        "/api/portfolio/trade",
        json={"ticker": "aapl", "quantity": 5, "side": "buy"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ticker"] == "AAPL"
    assert body["side"] == "buy"
    assert body["quantity"] == pytest.approx(5)
    assert body["price"] == pytest.approx(100.0)
    assert body["status"] == "filled"
    assert body["cash_balance"] == pytest.approx(9500.0)
    assert body["total_value"] == pytest.approx(10000.0)

    history = client.get("/api/portfolio/history").json()
    assert len(history["snapshots"]) == 1
    assert history["snapshots"][0]["total_value"] == pytest.approx(10000.0)


def test_trade_sell_success(client: TestClient, cache: PriceCache) -> None:
    client.post(
        "/api/portfolio/trade",
        json={"ticker": "MSFT", "quantity": 2, "side": "buy"},
    )
    cache.update("MSFT", 250.0)
    resp = client.post(
        "/api/portfolio/trade",
        json={"ticker": "MSFT", "quantity": 2, "side": "sell"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["side"] == "sell"
    assert body["price"] == pytest.approx(250.0)
    assert body["cash_balance"] == pytest.approx(10000.0 - 400.0 + 500.0)


def test_trade_rejection_returns_4xx_with_error_and_no_state_change(
    client: TestClient,
) -> None:
    resp = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 1000, "side": "buy"},
    )
    assert 400 <= resp.status_code < 500
    body = resp.json()
    assert "detail" in body and body["detail"]

    portfolio = client.get("/api/portfolio").json()
    assert portfolio["cash_balance"] == pytest.approx(10000.0)
    assert portfolio["positions"] == []
    # Rejection must not record a snapshot either.
    assert client.get("/api/portfolio/history").json()["snapshots"] == []


def test_trade_rejects_sell_without_position(client: TestClient) -> None:
    resp = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 1, "side": "sell"},
    )
    assert 400 <= resp.status_code < 500
    assert resp.json()["detail"]


def test_trade_rejects_unpriced_ticker(client: TestClient) -> None:
    resp = client.post(
        "/api/portfolio/trade",
        json={"ticker": "ZZZZ", "quantity": 1, "side": "buy"},
    )
    assert 400 <= resp.status_code < 500
    assert "ZZZZ" in resp.json()["detail"]


def test_trade_request_validation_errors(client: TestClient) -> None:
    # non-positive quantity
    r1 = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 0, "side": "buy"},
    )
    assert r1.status_code == 422

    # invalid side
    r2 = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 1, "side": "hold"},
    )
    assert r2.status_code == 422

    # missing ticker
    r3 = client.post(
        "/api/portfolio/trade",
        json={"quantity": 1, "side": "buy"},
    )
    assert r3.status_code == 422


# ----------------------------------------------------------------------
# GET /api/portfolio/history
# ----------------------------------------------------------------------
def test_history_empty_list(client: TestClient) -> None:
    resp = client.get("/api/portfolio/history")
    assert resp.status_code == 200
    assert resp.json() == {"snapshots": []}


def test_history_records_snapshot_per_trade_chronologically(
    client: TestClient, cache: PriceCache
) -> None:
    client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    cache.update("AAPL", 120.0)
    client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 5, "side": "sell"},
    )

    snapshots = client.get("/api/portfolio/history").json()["snapshots"]
    assert len(snapshots) == 2
    # buy @100: cash 9000 + 1000 = 10000
    assert snapshots[0]["total_value"] == pytest.approx(10000.0)
    # sell 5 @120: cash 9600 + 5*120 = 10200
    assert snapshots[1]["total_value"] == pytest.approx(10200.0)
    for point in snapshots:
        assert isinstance(point["recorded_at"], str) and point["recorded_at"]