"""Market-order trade engine for FinAlly (docs/specs/database-and-portfolio.md §4).

Rules implemented here:

- Market orders fill instantly at the current ``PriceCache`` price, zero fees.
- Buy validation: reject non-positive quantity, unknown/unpriced ticker, or a
  cost exceeding ``cash_balance`` (state unchanged on rejection).
- Weighted average cost on buys.
- Sell validation: reject non-positive quantity or quantity exceeding the owned
  position (no short selling); state unchanged on rejection.
- Sells credit cash and remove the position row when quantity reaches zero.

No SQL lives in this module — all persistence goes through the repository
argument (``PortfolioRepository``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.market.cache import PriceCache

VALID_SIDES = ("buy", "sell")


@dataclass
class TradeResult:
    """Outcome of a trade attempt.

    ``ok`` is False for rejected orders, in which case ``error`` carries a
    human-readable explanation suitable for a 4xx HTTP response.
    """

    ok: bool
    ticker: str
    side: str
    quantity: float
    price: float | None = None
    error: str | None = None
    trade_id: int | None = None
    cash_balance: float | None = None
    position_quantity: float | None = None
    position_avg_cost: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)


def _reject(ticker: str, side: str, quantity: float, error: str) -> TradeResult:
    return TradeResult(
        ok=False,
        ticker=ticker,
        side=side,
        quantity=float(quantity),
        price=None,
        error=error,
    )


def _current_price(cache: PriceCache, ticker: str) -> float | None:
    quote = cache.get(ticker)
    if quote is None:
        return None
    price = quote.get("price")
    if price is None or price <= 0:
        return None
    return float(price)


def execute_trade(
    repo: Any,
    cache: PriceCache,
    ticker: str,
    quantity: float,
    side: str,
) -> TradeResult:
    """Execute a single market order against the repository and price cache."""
    symbol = (ticker or "").strip().upper()
    side_norm = (side or "").strip().lower()

    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        return _reject(symbol, side_norm, 0.0, "Quantity must be a number")

    if side_norm not in VALID_SIDES:
        return _reject(symbol, side_norm, qty, "Side must be 'buy' or 'sell'")

    if qty <= 0 or qty != qty:  # <= 0 or NaN
        return _reject(symbol, side_norm, qty, "Quantity must be greater than zero")

    price = _current_price(cache, symbol)
    if price is None:
        return _reject(symbol, side_norm, qty, f"No price available for {symbol or 'ticker'}")

    cash = float(repo.get_cash_balance())

    if side_norm == "buy":
        cost = qty * price
        if cost > cash + 1e-9:
            return _reject(
                symbol,
                side_norm,
                qty,
                f"Insufficient cash: order costs {cost:.2f} but balance is {cash:.2f}",
            )

        existing = repo.get_position(symbol)
        if existing is None:
            new_qty = qty
            new_avg = price
        else:
            old_qty = float(existing["quantity"])
            old_avg = float(existing["avg_cost"])
            new_qty = old_qty + qty
            new_avg = (old_qty * old_avg + qty * price) / new_qty if new_qty else price

        new_cash = cash - cost
        repo.set_cash_balance(new_cash)
        repo.upsert_position(symbol, new_qty, new_avg)
        trade_id = repo.insert_trade(symbol, "buy", qty, price)

        return TradeResult(
            ok=True,
            ticker=symbol,
            side="buy",
            quantity=qty,
            price=price,
            trade_id=trade_id,
            cash_balance=new_cash,
            position_quantity=new_qty,
            position_avg_cost=new_avg,
        )

    # ---- sell ----
    existing = repo.get_position(symbol)
    owned = float(existing["quantity"]) if existing is not None else 0.0
    if existing is None or qty > owned + 1e-9:
        return _reject(
            symbol,
            side_norm,
            qty,
            f"Insufficient position: cannot sell {qty:g} of {symbol} (owned {owned:g})",
        )

    proceeds = qty * price
    new_cash = cash + proceeds
    remaining = owned - qty
    avg_cost = float(existing["avg_cost"])

    repo.set_cash_balance(new_cash)
    if remaining <= 1e-9:
        repo.delete_position(symbol)
        remaining = 0.0
    else:
        repo.upsert_position(symbol, remaining, avg_cost)
    trade_id = repo.insert_trade(symbol, "sell", qty, price)

    return TradeResult(
        ok=True,
        ticker=symbol,
        side="sell",
        quantity=qty,
        price=price,
        trade_id=trade_id,
        cash_balance=new_cash,
        position_quantity=remaining,
        position_avg_cost=avg_cost,
    )