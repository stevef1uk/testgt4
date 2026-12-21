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
_REPLY_KEYS = ("reply", "response", "message", "content")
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


def parse_llm_reply(raw: str | None) -> ParsedReply:
    """Parse raw model output into reply text plus optional actions.

    Fenced JSON is unwrapped. Valid JSON objects yield their reply text and
    trade/watchlist actions. Anything else (malformed JSON, plain text) is
    returned as clean text with fence markers removed and no actions.
    """
    if not raw:
        return ParsedReply(reply="")
    body = clean_reply(_FENCE_MARK.sub("", raw))
    try:
        data = json.loads(body)
    except ValueError:
        return ParsedReply(reply=body)
    if not isinstance(data, dict):
        return ParsedReply(reply=body)
    return _from_object(data)