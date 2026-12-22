"""Chat route for the FinAlly assistant.

POST /api/chat delegates to the chat service. The completion function and the
state provider are FastAPI dependencies so they can be overridden in tests
(LLM_MOCK=true) without touching this module.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.routes_portfolio import _get_cache, _get_repo
from app.llm import chat_service
from app.llm.client import complete_sync
from app.portfolio.engine import execute_trade
from app.portfolio.snapshots import record_snapshot

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[dict[str, Any]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    reply: str
    actions: list[dict[str, Any]] = Field(default_factory=list)


StateFn = Callable[[], tuple[Mapping[str, float], Mapping[str, Any]]]


def get_completion() -> chat_service.CompletionFn:
    return complete_sync


def get_state(request: Request) -> StateFn:
    repo = _get_repo(request)
    cache = _get_cache(request)

    def _state() -> tuple[Mapping[str, float], Mapping[str, Any]]:
        prices = {ticker: float(q["price"]) for ticker, q in cache.all().items()}
        positions = [
            {
                "ticker": str(row["ticker"]),
                "quantity": float(row["quantity"]),
                "avg_cost": float(row["avg_cost"]),
                "current_price": float(
                    (cache.get(str(row["ticker"])) or {}).get("price", row["avg_cost"])
                ),
            }
            for row in repo.list_positions()
        ]
        cash = float(repo.get_cash_balance())
        portfolio: dict[str, Any] = {
            "cash": cash,
            "positions": positions,
            "total_value": cash
            + sum(p["quantity"] * p["current_price"] for p in positions),
        }
        return prices, portfolio

    return _state


def get_executor(request: Request) -> chat_service.ActionExecutor:
    repo = _get_repo(request)
    cache = _get_cache(request)

    def _execute(action: dict[str, Any]) -> dict[str, Any]:
        if action.get("type") == "watchlist":
            ticker = str(action.get("ticker", "")).strip().upper()
            verb = str(action.get("action", "")).strip().lower()
            if not ticker:
                return {"ok": False, "ticker": ticker, "side": verb, "error": "ticker is required"}
            if verb == "add":
                repo.add_watchlist(ticker)
            elif verb == "remove":
                repo.remove_watchlist(ticker)
            else:
                return {"ok": False, "ticker": ticker, "side": verb, "error": f"unsupported watchlist action: {verb}"}
            return {"ok": True, "ticker": ticker, "side": verb, "error": None}
        result = execute_trade(
            repo,
            cache,
            str(action.get("ticker", "")),
            float(action.get("quantity", 0) or 0),
            str(action.get("action", "")),
        )
        if result.ok:
            record_snapshot(repo, cache)
        return {
            "ok": bool(result.ok),
            "ticker": result.ticker,
            "side": result.side,
            "quantity": float(result.quantity),
            "price": float(result.price) if result.price is not None else None,
            "error": result.error,
        }

    return _execute


@router.post("/chat", response_model=ChatResponse, status_code=200)
def post_chat(
    body: ChatRequest,
    completion: chat_service.CompletionFn = Depends(get_completion),
    state: StateFn = Depends(get_state),
    executor: chat_service.ActionExecutor = Depends(get_executor),
) -> ChatResponse:
    prices, portfolio = state()
    result = chat_service.respond_structured(
        completion, body.history, body.message, prices, portfolio, executor
    )
    return ChatResponse(reply=result.reply, actions=result.actions)