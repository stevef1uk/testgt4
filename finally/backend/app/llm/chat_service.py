"""Chat service for the FinAlly assistant.

Builds the prompt from live state, calls an injected LLM completion function,
and returns a cleaned reply. The completion function is injected so this module
does not depend on the client's transport (LiteLLM or direct OpenRouter HTTP).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .parser import parse_llm_reply
from .prompts import build_messages

CompletionFn = Callable[[list[dict]], str]
# Executes one parsed trade or watchlist action and returns a result dict.
# Injected by the caller so this module stays independent of the portfolio engine.
ActionExecutor = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass
class ChatResult:
    reply: str
    trade: dict[str, Any] | None = None
    watchlist_actions: list[dict[str, Any]] = field(default_factory=list)
    executed: list[dict[str, Any]] = field(default_factory=list)
    # Flat per-action results: {"type": "trade"|"watchlist", **executor_result}.
    actions: list[dict[str, Any]] = field(default_factory=list)


def respond_structured(
    completion: CompletionFn,
    history: Sequence[Mapping[str, Any]],
    user_message: str,
    watchlist_prices: Mapping[str, float],
    portfolio: Mapping[str, Any],
    executor: ActionExecutor | None = None,
) -> ChatResult:
    """Return the reply plus parsed actions; run actions through executor if given."""
    messages = build_messages(
        list(history),
        user_message,
        dict(watchlist_prices),
        dict(portfolio),
    )
    parsed = parse_llm_reply(completion(messages))
    executed: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    if executor is not None:
        if parsed.trade is not None:
            result = executor({"type": "trade", **parsed.trade})
            executed.append({"type": "trade", "result": result})
            actions.append({"type": "trade", **result})
        for action in parsed.watchlist_actions:
            result = executor({"type": "watchlist", **action})
            executed.append({"type": "watchlist", "result": result})
            actions.append({"type": "watchlist", **result})
    return ChatResult(
        reply=parsed.reply,
        trade=parsed.trade,
        watchlist_actions=parsed.watchlist_actions,
        executed=executed,
        actions=actions,
    )


def respond(
    completion: CompletionFn,
    history: Sequence[Mapping[str, Any]],
    user_message: str,
    watchlist_prices: Mapping[str, float],
    portfolio: Mapping[str, Any],
) -> str:
    """Return the assistant's clean plain-text reply to user_message."""
    return respond_structured(
        completion, history, user_message, watchlist_prices, portfolio
    ).reply