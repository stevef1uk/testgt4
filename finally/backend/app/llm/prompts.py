"""Prompt builder for the FinAlly chat assistant.

Live watchlist prices and the current portfolio state are injected into the
system message; recent chat history is appended as prior turns, followed by
the user's message last.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

SYSTEM_FRAME = (
    "You are FinAlly, an AI trading assistant. You help the user analyze their "
    "portfolio, answer questions about their watchlist, and execute trades or "
    "watchlist changes on their behalf. Trades and watchlist changes you "
    "request are executed automatically. Reply in plain natural language."
)

SYSTEM_PROMPT = SYSTEM_FRAME


def format_watchlist_prices(prices: Mapping[str, float]) -> str:
    """Render watchlist entries as e.g. 'AAPL ($190.50), MSFT ($410.00)'."""
    if not prices:
        return "(watchlist is empty)"
    return ", ".join(f"{ticker} (${price:,.2f})" for ticker, price in prices.items())


def format_portfolio(portfolio: Mapping[str, Any]) -> str:
    """Render cash, positions, and total value for the prompt."""
    cash = float(portfolio.get("cash", 10_000.0))
    total = float(portfolio.get("total_value", cash))
    positions = portfolio.get("positions", []) or []
    lines = [f"Cash: ${cash:,.2f}", f"Total value: ${total:,.2f}"]
    if positions:
        lines.append("Positions:")
        for pos in positions:
            lines.append(
                f"  {pos.get('ticker')}: qty {pos.get('quantity')}, "
                f"avg cost ${float(pos.get('avg_cost', 0.0)):,.2f}, "
                f"price ${float(pos.get('current_price', 0.0)):,.2f}, "
                f"unrealized P&L ${float(pos.get('unrealized_pnl', 0.0)):,.2f}"
            )
    else:
        lines.append("Positions: none")
    return "\n".join(lines)


def build_system_message(
    watchlist_prices: Mapping[str, float], portfolio: Mapping[str, Any]
) -> dict[str, str]:
    content = (
        f"{SYSTEM_FRAME}\n\n"
        f"Watchlist prices: {format_watchlist_prices(watchlist_prices)}\n\n"
        f"Portfolio:\n{format_portfolio(portfolio)}"
    )
    return {"role": "system", "content": content}


def build_messages(
    history: Sequence[Mapping[str, Any]],
    user_message: str,
    watchlist_prices: Mapping[str, float],
    portfolio: Mapping[str, Any],
) -> list[dict]:
    """Return the full message list: system prompt, history in order, then the user message."""
    messages: list[dict] = [build_system_message(watchlist_prices, portfolio)]
    for item in history:
        messages.append({"role": item.get("role", "user"), "content": item.get("content", "")})
    messages.append({"role": "user", "content": user_message})
    return messages