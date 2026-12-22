"""Tests for app.api.schemas Pydantic contracts."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.api import schemas


def test_all_nine_models_exist() -> None:
    for name in (
        "TradeRequest",
        "TradeResponse",
        "PortfolioResponse",
        "HistoryResponse",
        "WatchlistItem",
        "WatchlistAddRequest",
        "ChatRequest",
        "ChatResponse",
        "HealthResponse",
    ):
        assert hasattr(schemas, name), f"missing model {name}"


def test_trade_request_accepts_valid_payloads() -> None:
    buy = schemas.TradeRequest(ticker="aapl", quantity=2.5, side="buy")
    assert buy.ticker == "AAPL"
    assert buy.quantity == pytest.approx(2.5)
    assert buy.side == "buy"

    sell = schemas.TradeRequest(ticker="MSFT", quantity=1, side="sell")
    assert sell.side == "sell"


@pytest.mark.parametrize("qty", [0, -1, -0.001])
def test_trade_request_rejects_non_positive_quantity(qty: float) -> None:
    with pytest.raises(ValidationError):
        schemas.TradeRequest(ticker="AAPL", quantity=qty, side="buy")


def test_trade_request_rejects_invalid_side() -> None:
    with pytest.raises(ValidationError):
        schemas.TradeRequest(ticker="AAPL", quantity=1, side="hold")


def test_trade_response_fields() -> None:
    resp = schemas.TradeResponse(
        ticker="AAPL", side="buy", quantity=2.0, price=10.0, status="filled"
    )
    data = resp.model_dump()
    assert data["ticker"] == "AAPL"
    assert data["side"] == "buy"
    assert data["quantity"] == pytest.approx(2.0)
    assert data["price"] == pytest.approx(10.0)


def test_portfolio_position_entry_fields() -> None:
    pos = schemas.PortfolioPosition(
        ticker="AAPL",
        quantity=10.0,
        avg_cost=90.0,
        current_price=100.0,
        unrealized_pnl=100.0,
        change_percent=11.11,
    )
    data = pos.model_dump()
    for key in (
        "ticker",
        "quantity",
        "avg_cost",
        "current_price",
        "unrealized_pnl",
        "change_percent",
    ):
        assert key in data


def test_portfolio_response_structure() -> None:
    resp = schemas.PortfolioResponse(
        cash_balance=9000.0,
        total_value=10000.0,
        unrealized_pnl=100.0,
        positions=[
            schemas.PortfolioPosition(
                ticker="AAPL",
                quantity=10.0,
                avg_cost=90.0,
                current_price=100.0,
                unrealized_pnl=100.0,
                change_percent=11.11,
            )
        ],
    )
    data = resp.model_dump()
    assert data["cash_balance"] == pytest.approx(9000.0)
    assert data["total_value"] == pytest.approx(10000.0)
    assert data["unrealized_pnl"] == pytest.approx(100.0)
    assert len(data["positions"]) == 1
    assert data["positions"][0]["ticker"] == "AAPL"


def test_history_response_entries() -> None:
    resp = schemas.HistoryResponse(
        snapshots=[schemas.HistoryPoint(recorded_at="2024-01-01T00:00:00.000Z", total_value=10000.0)]
    )
    data = resp.model_dump()
    entry = data["snapshots"][0]
    assert entry["recorded_at"] == "2024-01-01T00:00:00.000Z"
    assert entry["total_value"] == pytest.approx(10000.0)


def test_watchlist_models() -> None:
    item = schemas.WatchlistItem(
        ticker="AAPL",
        price=100.0,
        previous_price=99.0,
        change=1.0,
        change_percent=1.0101,
    )
    data = item.model_dump()
    for key in ("ticker", "price", "previous_price", "change", "change_percent"):
        assert key in data

    req = schemas.WatchlistAddRequest(ticker="aapl")
    assert req.ticker == "AAPL"


def test_chat_models() -> None:
    req = schemas.ChatRequest(message="buy 1 AAPL")
    assert req.message == "buy 1 AAPL"

    resp = schemas.ChatResponse(reply="Done.", actions=[{"type": "trade"}])
    data = resp.model_dump()
    assert data["reply"] == "Done."
    assert data["actions"] == [{"type": "trade"}]


def test_health_response_serializes_exactly() -> None:
    resp = schemas.HealthResponse()
    assert resp.model_dump() == {"status": "ok"}
    assert json.loads(resp.model_dump_json()) == {"status": "ok"}


def test_schemas_module_contains_no_routes_or_sql() -> None:
    from pathlib import Path

    text = (Path(__file__).resolve().parent / "schemas.py").read_text(encoding="utf-8").upper()
    assert "APIRouter" not in text
    assert "SELECT " not in text
    assert "INSERT INTO" not in text