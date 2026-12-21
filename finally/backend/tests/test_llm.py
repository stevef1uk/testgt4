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
from app.llm.parser import clean_reply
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
    return app


def test_post_chat_returns_reply() -> None:
    client = TestClient(_make_app({"AAPL": 190.5}, {"cash": 10000.0, "total_value": 10000.0}))
    resp = client.post("/api/chat", json={"message": "hi", "history": []})
    assert resp.status_code == 200
    assert resp.json() == {"reply": "Hello from the mock.\n\nBye"}


def test_post_chat_rejects_empty_message() -> None:
    client = TestClient(_make_app({}, {"cash": 0.0, "total_value": 0.0}))
    resp = client.post("/api/chat", json={"message": "", "history": []})
    assert resp.status_code == 422