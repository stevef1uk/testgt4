"""Reply parser for the FinAlly chat assistant.

clean_reply guarantees plain text (no control characters, normalized line
endings, no runaway blank lines). parse_llm_reply additionally unwraps fenced
JSON, extracts the reply text, and lifts trade and watchlist actions out of
structured model output. It is a pure function with no network access.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_EXTRA_BLANK_LINES = re.compile(r"\n{3,}")
_FENCE_MARK = re.compile(r"```[A-Za-z0-9_-]*")
_REPLY_KEYS = ("reply", "response", "message", "content", "error", "suggestion")
_DECODER = json.JSONDecoder()
_TRADE_ACTIONS = frozenset({"buy", "sell"})


@dataclass
class ParsedReply:
    reply: str
    trade: dict[str, Any] | None = None
    watchlist_actions: list[dict[str, Any]] = field(default_factory=list)


def clean_reply(raw: str | None) -> str:
    """Return the model reply as clean plain text."""
    if not raw:
        return ""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHARS.sub("", text)
    text = _EXTRA_BLANK_LINES.sub("\n\n", text)
    return text.strip()


def _is_trade(obj: dict[str, Any]) -> bool:
    action = obj.get("action")
    ticker = obj.get("ticker", obj.get("symbol"))
    return (
        isinstance(action, str)
        and action.lower() in _TRADE_ACTIONS
        and isinstance(ticker, str)
    )


def _trade_confirmation(trade: dict[str, Any]) -> str:
    action = str(trade.get("action", "")).upper()
    ticker = str(trade.get("ticker", trade.get("symbol", ""))).upper()
    quantity = trade.get("quantity", trade.get("qty", ""))
    return f"Order {action} {quantity} {ticker}: executed."


def _from_object(data: dict[str, Any]) -> ParsedReply:
    trade: dict[str, Any] | None = None
    if _is_trade(data):
        trade = data
    elif isinstance(data.get("trade"), dict) and _is_trade(data["trade"]):
        trade = data["trade"]

    watchlist_raw = data.get("watchlist_actions", data.get("watchlist"))
    watchlist: list[dict[str, Any]] = []
    if isinstance(watchlist_raw, list):
        watchlist = [item for item in watchlist_raw if isinstance(item, dict)]

    text = next(
        (
            data[key].strip()
            for key in _REPLY_KEYS
            if isinstance(data.get(key), str) and data[key].strip()
        ),
        "",
    )
    if trade is not None:
        confirmation = _trade_confirmation(trade)
        text = f"{text}\n{confirmation}" if text else confirmation
    return ParsedReply(reply=clean_reply(text), trade=trade, watchlist_actions=watchlist)


def _decode_object(body: str) -> tuple[dict[str, Any] | None, str]:
    """Find a JSON object in model output.

    Unwraps stringified JSON, then falls back to the first JSON object embedded
    in surrounding prose. Returns (object or None, text to use when no object).
    """
    candidate: Any = body
    for _ in range(2):
        if not isinstance(candidate, str):
            break
        try:
            candidate = json.loads(candidate)
        except ValueError:
            break
    if isinstance(candidate, dict):
        return candidate, body
    text = candidate if isinstance(candidate, str) else body
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            obj, _end = _DECODER.raw_decode(text, index)
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj, text
    return None, text


def parse_structured_reply(raw: str | None) -> ParsedReply:
    """Parse raw model output into reply text plus optional actions.

    Fenced JSON, stringified JSON, and a JSON object embedded in prose are all
    handled. Reply text is taken from reply/response/message/content/error/
    suggestion keys; trade actions become a confirmation string. Malformed or
    plain input is returned as clean text with fence markers removed. Never
    raises.
    """
    if not raw:
        return ParsedReply(reply="")
    body = clean_reply(_FENCE_MARK.sub("", raw))
    data, text = _decode_object(body)
    if data is None:
        return ParsedReply(reply=clean_reply(text))
    return _from_object(data)


def parse_llm_reply(raw: str | None) -> ParsedReply:
    """Backward-compatible alias for parse_structured_reply."""
    return parse_structured_reply(raw)