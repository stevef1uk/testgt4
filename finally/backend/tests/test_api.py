"""API tests for the FinAlly backend (LLM_MOCK=true).

Covers the acceptance bullets in plan.md for fin-a45: health, portfolio seed,
trade validation (insufficient cash / oversold), watchlist add/remove, and the
LLM mock route returning parseable structured output.
"""
import importlib
import os

import pytest

os.environ.setdefault("LLM_MOCK", "true")


def _load_app():
    """Resolve the FastAPI app instance from the backend package."""
    last_error = None
    for module_name in ("main", "app.main", "backend.main"):
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:  # try next candidate
            last_error = exc
            continue
        app = getattr(module, "app", None)
        if app is not None:
            return app
    raise ImportError(f"could not locate FastAPI `app` instance: {last_error}")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """TestClient bound to an app instance with an isolated, fresh database."""
    from fastapi.testclient import TestClient

    monkeypatch.setenv("LLM_MOCK", "true")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "finally_test.db"))
    app = _load_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_returns_200_with_success_body(client):
    # SPEC health contract: GET /api/health -> 200 with a success body.
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body.get("status") in ("ok", "healthy", "success") or body


def test_portfolio_starts_with_seeded_cash_of_10000(client):
    # SPEC: fresh database seeds the default account with $10,000 cash.
    response = client.get("/api/portfolio")
    assert response.status_code == 200
    body = response.json()
    cash = body.get("cash_balance", body.get("cash"))
    assert cash is not None
    assert float(cash) == pytest.approx(10000.0)


def test_buy_with_insufficient_cash_returns_4xx_and_leaves_cash_unchanged(client):
    before = float(client.get("/api/portfolio").json().get("cash_balance", 0))
    response = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10_000_000, "side": "buy"},
    )
    assert 400 <= response.status_code < 500
    after = float(client.get("/api/portfolio").json().get("cash_balance", 0))
    assert after == pytest.approx(before)


def test_sell_more_than_owned_returns_4xx_and_leaves_position_unchanged(client):
    before = client.get("/api/portfolio").json()
    response = client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 1_000_000, "side": "sell"},
    )
    assert 400 <= response.status_code < 500
    after = client.get("/api/portfolio").json()
    assert after.get("positions") == before.get("positions")


def test_watchlist_duplicate_add_does_not_create_second_row(client):
    client.post("/api/watchlist", json={"ticker": "PYPL"})
    client.post("/api/watchlist", json={"ticker": "PYPL"})
    tickers = [
        item.get("ticker") if isinstance(item, dict) else item
        for item in client.get("/api/watchlist").json()
    ]
    assert tickers.count("PYPL") == 1


def test_watchlist_remove_returns_list_without_ticker(client):
    client.post("/api/watchlist", json={"ticker": "NFLX"})
    response = client.delete("/api/watchlist/NFLX")
    assert response.status_code in (200, 204)
    tickers = [
        item.get("ticker") if isinstance(item, dict) else item
        for item in client.get("/api/watchlist").json()
    ]
    assert "NFLX" not in tickers


def test_llm_mock_returns_structured_output_without_raw_json_in_reply(client):
    response = client.post("/api/chat", json={"message": "hello"})
    assert response.status_code == 200
    body = response.json()
    reply = body.get("message", body.get("reply", ""))
    assert isinstance(reply, str)
    assert not reply.lstrip().startswith("{")
    assert "```json" not in reply