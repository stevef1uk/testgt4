"""Tests for the portfolio router (canonical three routes)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes_portfolio
from app.market.cache import PriceCache
from app.portfolio.repository import PortfolioRepository


@pytest.fixture()
def app(tmp_path: Path) -> FastAPI:
    application = FastAPI()
    application.include_router(routes_portfolio.router)
    application.state.repo = PortfolioRepository(tmp_path / "routes_test.db")
    cache = PriceCache()
    cache.update("AAPL", 10.0)
    cache.update("MSFT", 20.0)
    application.state.cache = cache
    yield application
    application.state.repo.close()


@pytest.fixture()
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def test_canonical_routes_registered(app: FastAPI) -> None:
    paths = {(r.path, tuple(sorted(r.methods))) for r in app.routes if hasattr(r, "methods")}
    assert ("/api/portfolio", ("GET",)) in paths
    assert ("/api/portfolio/trade", ("POST",)) in paths
    assert ("/api/portfolio/history", ("GET",)) in paths


def test_get_portfolio_fresh_state(client: TestClient) -> None:
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    data = resp.json()
    assert data["cash_balance"] == pytest.approx(10000.0)
    assert data["total_value"] == pytest.approx(10000.0)
    assert data["unrealized_pnl"] == pytest.approx(0.0)
    assert data["positions"] == []


def test_post_trade_buy_then_portfolio_reflects_position(client: TestClient) -> None:
    resp = client.post(
        "/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ticker"] == "AAPL"
    assert body["side"] == "buy"
    assert body["quantity"] == pytest.approx(10.0)
    assert body["price"] == pytest.approx(10.0)

    portfolio = client.get("/api/portfolio").json()
    assert portfolio["cash_balance"] == pytest.approx(9900.0)
    assert portfolio["total_value"] == pytest.approx(10000.0)
    assert len(portfolio["positions"]) == 1
    pos = portfolio["positions"][0]
    assert pos["ticker"] == "AAPL"
    assert pos["quantity"] == pytest.approx(10.0)
    assert pos["avg_cost"] == pytest.approx(10.0)
    assert pos["current_price"] == pytest.approx(10.0)
    assert pos["unrealized_pnl"] == pytest.approx(0.0)
    assert pos["change_percent"] == pytest.approx(0.0)


def test_trade_records_post_trade_snapshot(client: TestClient) -> None:
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "buy"})
    history = client.get("/api/portfolio/history")
    assert history.status_code == 200
    snaps = history.json()["snapshots"]
    assert len(snaps) == 1
    assert snaps[0]["total_value"] == pytest.approx(10000.0)
    assert snaps[0]["recorded_at"]


def test_unrealized_pnl_computed_from_cache(client: TestClient, app: FastAPI) -> None:
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    app.state.cache.update("AAPL", 12.0)
    data = client.get("/api/portfolio").json()
    pos = data["positions"][0]
    assert pos["current_price"] == pytest.approx(12.0)
    assert pos["unrealized_pnl"] == pytest.approx(20.0)
    assert pos["change_percent"] == pytest.approx(20.0)
    assert data["unrealized_pnl"] == pytest.approx(20.0)
    assert data["total_value"] == pytest.approx(10020.0)


def test_sell_happy_path(client: TestClient) -> None:
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "buy"})
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "sell"})
    assert resp.status_code == 200
    assert resp.json()["side"] == "sell"
    data = client.get("/api/portfolio").json()
    assert data["positions"] == []
    assert data["cash_balance"] == pytest.approx(10000.0)


def test_insufficient_cash_returns_4xx_and_leaves_state(client: TestClient) -> None:
    resp = client.post(
        "/api/portfolio/trade", json={"ticker": "MSFT", "quantity": 1000, "side": "buy"}
    )
    assert 400 <= resp.status_code < 500
    assert resp.json()["detail"]
    data = client.get("/api/portfolio").json()
    assert data["cash_balance"] == pytest.approx(10000.0)
    assert data["positions"] == []


def test_oversell_returns_4xx_and_leaves_state(client: TestClient) -> None:
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "buy"})
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "sell"})
    assert 400 <= resp.status_code < 500
    assert resp.json()["detail"]
    data = client.get("/api/portfolio").json()
    assert len(data["positions"]) == 1
    assert data["positions"][0]["quantity"] == pytest.approx(1.0)


def test_invalid_quantity_and_side_return_422(client: TestClient) -> None:
    bad_qty = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 0, "side": "buy"})
    assert 400 <= bad_qty.status_code < 500
    bad_side = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "hold"})
    assert 400 <= bad_side.status_code < 500
    assert client.get("/api/portfolio").json()["cash_balance"] == pytest.approx(10000.0)


def test_unknown_ticker_returns_4xx(client: TestClient) -> None:
    resp = client.post(
        "/api/portfolio/trade", json={"ticker": "ZZZZ", "quantity": 1, "side": "buy"}
    )
    assert 400 <= resp.status_code < 500
    assert resp.json()["detail"]


def test_history_empty_initially(client: TestClient) -> None:
    resp = client.get("/api/portfolio/history")
    assert resp.status_code == 200
    assert resp.json()["snapshots"] == []


def test_routes_module_has_no_inline_sql() -> None:
    text = (Path(__file__).resolve().parent / "routes_portfolio.py").read_text(encoding="utf-8").upper()
    assert "SELECT " not in text
    assert "INSERT INTO" not in text