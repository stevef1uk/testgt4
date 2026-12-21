"""Chat service for the FinAlly assistant.

Builds the prompt from live state, calls an injected LLM completion function,
and returns a cleaned reply. The completion function is injected so this module
does not depend on the client's transport (LiteLLM or direct OpenRouter HTTP).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .parser import clean_reply
from .prompts import build_messages

CompletionFn = Callable[[list[dict]], str]


def respond(
    completion: CompletionFn,
    history: Sequence[Mapping[str, Any]],
    user_message: str,
    watchlist_prices: Mapping[str, float],
    portfolio: Mapping[str, Any],
) -> str:
    """Return the assistant's clean plain-text reply to user_message."""
    messages = build_messages(
        list(history),
        user_message,
        dict(watchlist_prices),
        dict(portfolio),
    )
    return clean_reply(completion(messages))