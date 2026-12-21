"""Prompt builder for the FinAlly chat assistant.

Prompt text lives here (not in client.py). Live watchlist prices and the
current portfolio state are injected into the system message; recent chat
history is appended as prior turns. Inputs are plain values so this module
does not depend on the price cache or portfolio repository.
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


def format_watchlist_prices(prices: Sequence[tuple[str, float]]) -> str:
    """Render watchlist entries as e.g. 'AAPL ($190.50), MSFT ($410.00)'."""
    if not prices:
        return "(watchlist is empty)"
    return ", ".join(f"{ticker} (${price:,.2f})" for ticker, price in prices)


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
                f"- {pos['ticker']}: {pos['quantity']} shares @ "
                f"avg ${float(pos['avg_cost']):,.2f}"
            )
    else:
        lines.append("Positions: none")
    return "\n".join(lines)


def build_system_message(
    prices: Sequence[tuple[str, float]],
    portfolio: Mapping[str, Any],
) -> dict[str, str]:
    """Build the system message with live prices and portfolio state."""
    content = (
        f"{SYSTEM_FRAME}\n\n"
        f"Watchlist prices: {format_watchlist_prices(prices)}\n\n"
        f"Portfolio:\n{format_portfolio(portfolio)}"
    )
    return {"role": "system", "content": content}


def build_messages(
    prices: Sequence[tuple[str, float]],
    portfolio: Mapping[str, Any],
    history: Sequence[Mapping[str, str]],
    user_message: str,
) -> list[dict[str, str]]:
    """Assemble system message, recent history, and the new user message."""
    messages = [build_system_message(prices, portfolio)]
    for turn in history:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages