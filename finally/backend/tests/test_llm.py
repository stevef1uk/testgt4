"""Tests for the LLM assistant: prompt builder, parser, chat service, and route.

Runs deterministically with LLM_MOCK=true; no network calls are made because
the completion function is always a local fake.
"""
from __future__ import annotations

import os

os.environ.setdefault("LLM_MOCK", "true")

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes_chat
from app.llm import chat_service
from types import SimpleNamespace

from app.llm.parser import clean_reply, parse_structured_reply
from app.llm.prompts import SYSTEM_PROMPT, build_messages


def _fake_completion(messages: list[dict]) -> str:
    return "  Hello from the mock.\r\n\r\n\r\n\r\nBye  "


def test_system_prompt_has_identity_line() -> None:
    assert "FinAlly, an AI trading assistant" in SYSTEM_PROMPT


def test_build_messages_injects_live_prices_with_two_decimals() -> None:
    msgs = build_messages(
        [], "hi", {"AAPL": 190.5, "MSFT": 410.0}, {"cash": 1000.0, "total_value": 1000.0}
    )
    system = msgs[0]["content"]
    assert "AAPL ($190.50)" in system
    assert "MSFT ($410.00)" in system


def test_build_messages_uses_thousands_separators_for_cash_and_total() -> None:
    msgs = build_messages(
        [], "hi", {}, {"cash": 12345.6, "total_value": 20000.0}
    )
    system = msgs[0]["content"]
    assert "$12,345.60" in system
    assert "$20,000.00" in system


def test_build_messages_keeps_history_order_and_user_message_last() -> None:
    history = [
        {"role": "user", "content": "first"},
        {"role": "assistant", "content": "second"},
    ]
    msgs = build_messages(history, "last", {}, {"cash": 0.0, "total_value": 0.0})
    contents = [m["content"] for m in msgs[1:]]
    assert contents == ["first", "second", "last"]
    assert msgs[-1]["role"] == "user"


def test_clean_reply_strips_control_chars_and_extra_blank_lines() -> None:
    assert clean_reply("  Hi\r\n\r\n\r\n\r\nThere\x00  ") == "Hi\n\nThere"


def test_clean_reply_handles_none_and_empty() -> None:
    assert clean_reply(None) == ""
    assert clean_reply("") == ""


def test_chat_service_returns_cleaned_reply() -> None:
    reply = chat_service.respond(
        _fake_completion, [], "hello", {"AAPL": 190.5}, {"cash": 10000.0, "total_value": 10000.0}
    )
    assert reply == "Hello from the mock.\n\nBye"


def _make_app(prices: dict[str, float], portfolio: dict) -> FastAPI:
    app = FastAPI()
    app.include_router(routes_chat.router)
    app.dependency_overrides[routes_chat.get_completion] = lambda: _fake_completion
    app.dependency_overrides[routes_chat.get_state] = lambda: (lambda: (prices, portfolio))
    app.dependency_overrides[routes_chat.get_executor] = lambda: (lambda action: {"ok": False})
    return app


def test_post_chat_returns_reply() -> None:
    client = TestClient(_make_app({"AAPL": 190.5}, {"cash": 10000.0, "total_value": 10000.0}))
    resp = client.post("/api/chat", json={"message": "hi", "history": []})
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "Hello from the mock.\n\nBye"
    assert body["actions"] == []


def test_post_chat_rejects_empty_message() -> None:
    client = TestClient(_make_app({}, {"cash": 0.0, "total_value": 0.0}))
    resp = client.post("/api/chat", json={"message": "", "history": []})
    assert resp.status_code == 422


class _FakeRepo:
    """Minimal repository stand-in exposing the reads used by chat wiring."""

    def __init__(self, cash: float = 10000.0) -> None:
        self._cash = cash
        self.watchlist_calls: list[tuple[str, str]] = []

    def list_positions(self) -> list[dict]:
        return []

    def get_cash_balance(self) -> float:
        return self._cash

    def add_watchlist(self, ticker: str) -> None:
        self.watchlist_calls.append(("add", ticker))

    def remove_watchlist(self, ticker: str) -> None:
        self.watchlist_calls.append(("remove", ticker))


def _wired_app(completion_text: str) -> FastAPI:
    """App using the real get_state/get_executor, reading app.state repo and cache."""
    from app.market.cache import PriceCache

    app = FastAPI()
    app.include_router(routes_chat.router)
    app.state.repo = _FakeRepo()
    app.state.cache = PriceCache()
    app.dependency_overrides[routes_chat.get_completion] = lambda: (lambda messages: completion_text)
    return app


def test_post_chat_trade_without_price_is_reported_not_executed() -> None:
    # Empty cache: execute_trade must reject with a price error, not fill.
    app = _wired_app('{"action": "buy", "ticker": "AAPL", "quantity": 2}')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "buy 2 AAPL", "history": []})
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "Order BUY 2 AAPL: executed."
    assert len(body["actions"]) == 1
    result = body["actions"][0]
    assert result["type"] == "trade"
    assert result["ok"] is False
    assert "No price available" in result["error"]


def test_post_chat_invalid_trade_is_plain_text_and_not_executed() -> None:
    # 'hold' is not a valid trade action: parser must not lift it as a trade.
    app = _wired_app('{"action": "hold", "ticker": "AAPL", "quantity": 2}')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "hold", "history": []})
    assert resp.status_code == 200
    body = resp.json()
    assert body["actions"] == []
    assert "{" not in body["reply"]


def test_post_chat_malformed_json_returns_text_without_fences() -> None:
    app = _wired_app('```json\n{"reply": "oops"\n```')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "hi", "history": []})
    assert resp.status_code == 200
    body = resp.json()
    assert body["actions"] == []
    assert "```" not in body["reply"]


def _stub_trade(monkeypatch, ok: bool, error: str | None = None, price: float = 190.5) -> None:
    """Replace the portfolio engine with a deterministic stub for route wiring tests."""

    def fake_execute(repo, cache, ticker, quantity, side):  # noqa: ANN001
        return SimpleNamespace(
            ok=ok,
            ticker=ticker,
            side=side,
            quantity=quantity,
            price=price if ok else None,
            error=error,
        )

    monkeypatch.setattr(routes_chat, "execute_trade", fake_execute)
    monkeypatch.setattr(routes_chat, "record_snapshot", lambda repo, cache: None)


def test_post_chat_buy_success_reports_filled_action(monkeypatch) -> None:
    _stub_trade(monkeypatch, ok=True)
    app = _wired_app('{"action": "buy", "ticker": "AAPL", "quantity": 2}')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "buy 2 AAPL", "history": []})
    assert resp.status_code == 200
    action = resp.json()["actions"][0]
    assert action["type"] == "trade"
    assert action["ok"] is True
    assert action["side"] == "buy"
    assert action["ticker"] == "AAPL"
    assert action["quantity"] == 2.0


def test_post_chat_sell_success_reports_filled_action(monkeypatch) -> None:
    _stub_trade(monkeypatch, ok=True)
    app = _wired_app('{"action": "sell", "ticker": "AAPL", "quantity": 1}')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "sell 1 AAPL", "history": []})
    assert resp.status_code == 200
    action = resp.json()["actions"][0]
    assert action["ok"] is True
    assert action["side"] == "sell"
    assert action["quantity"] == 1.0


def test_post_chat_insufficient_cash_is_reported_as_rejected(monkeypatch) -> None:
    _stub_trade(monkeypatch, ok=False, error="Insufficient cash")
    app = _wired_app('{"action": "buy", "ticker": "AAPL", "quantity": 1000}')
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "buy 1000 AAPL", "history": []})
    assert resp.status_code == 200
    action = resp.json()["actions"][0]
    assert action["ok"] is False
    assert "Insufficient cash" in action["error"]


def test_post_chat_watchlist_add_is_persisted() -> None:
    app = _wired_app(
        '{"reply": "Added", "watchlist_actions": [{"action": "add", "ticker": "PYPL"}]}'
    )
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "add PYPL", "history": []})
    assert resp.status_code == 200
    body = resp.json()
    assert body["reply"] == "Added"
    assert body["actions"][0]["type"] == "watchlist"
    assert body["actions"][0]["ok"] is True
    assert app.state.repo.watchlist_calls == [("add", "PYPL")]


def test_post_chat_watchlist_remove_is_persisted() -> None:
    app = _wired_app(
        '{"reply": "Removed", "watchlist_actions": [{"action": "remove", "ticker": "NFLX"}]}'
    )
    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "remove NFLX", "history": []})
    assert resp.status_code == 200
    assert resp.json()["actions"][0]["ok"] is True
    assert app.state.repo.watchlist_calls == [("remove", "NFLX")]


def test_parser_reads_error_and_suggestion_keys() -> None:
    assert parse_structured_reply('{"error": "Market closed"}').reply == "Market closed"
    assert parse_structured_reply('{"suggestion": "Try again"}').reply == "Try again"


def test_parser_reads_alternate_reply_keys() -> None:
    assert parse_structured_reply('{"response": "R"}').reply == "R"
    assert parse_structured_reply('{"message": "M"}').reply == "M"
    assert parse_structured_reply('{"content": "C"}').reply == "C"


def test_parser_extracts_json_object_embedded_in_prose() -> None:
    parsed = parse_structured_reply('Sure thing! {"reply": "Done"} Anything else?')
    assert parsed.reply == "Done"
    assert "{" not in parsed.reply


def test_parser_unwraps_stringified_json() -> None:
    import json

    stringified = json.dumps(json.dumps({"reply": "Unwrapped"}))
    parsed = parse_structured_reply(stringified)
    assert parsed.reply == "Unwrapped"
    assert "{" not in parsed.reply


def test_parser_action_shaped_json_becomes_confirmation() -> None:
    parsed = parse_structured_reply('{"action": "buy", "ticker": "AAPL", "quantity": 2}')
    assert parsed.reply == "Order BUY 2 AAPL: executed."
    assert parsed.trade is not None


def test_parser_malformed_input_does_not_raise() -> None:
    parsed = parse_structured_reply('{"reply": "unterminated')
    assert "{" not in parsed.reply or parsed.reply.startswith("{")
    assert parse_structured_reply("}{ not json ]").reply != ""


def test_call_llm_mock_mode_returns_mock_reply_without_network(monkeypatch) -> None:
    import asyncio

    from app.llm import client

    monkeypatch.setenv("LLM_MOCK", "true")

    async def _boom(messages):  # pragma: no cover - must not be reached
        raise AssertionError("network path reached in mock mode")

    monkeypatch.setattr(client, "_call_litellm", _boom)
    reply = asyncio.run(client.call_llm([{"role": "user", "content": "x"}]))
    assert reply == client.MOCK_REPLY


def test_call_llm_falls_back_to_http_when_litellm_fails(monkeypatch) -> None:
    import asyncio

    from app.llm import client

    monkeypatch.setenv("LLM_MOCK", "false")

    async def _fail(messages):
        raise RuntimeError("litellm down")

    monkeypatch.setattr(client, "_call_litellm", _fail)
    monkeypatch.setattr(client, "_call_openrouter_http", lambda messages: "from http")
    reply = asyncio.run(client.call_llm([{"role": "user", "content": "x"}]))
    assert reply == "from http"