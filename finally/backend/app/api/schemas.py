"""Pydantic request/response contracts for FinAlly (docs/specs/api-contracts.md §2).

Single source of truth for the API models. No route handlers and no SQL live
here.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _TickerNormalizingModel(BaseModel):
    """Shared config mixing in uppercase ticker normalization."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TradeRequest(_TickerNormalizingModel):
    """``POST /api/portfolio/trade`` payload."""

    ticker: str = Field(..., min_length=1, description="Ticker symbol")
    quantity: float = Field(..., gt=0, description="Fractional shares allowed; must be > 0")
    side: Literal["buy", "sell"] = Field(..., description="'buy' or 'sell'")

    @field_validator("ticker")
    @classmethod
    def _upper_ticker(cls, value: str) -> str:
        return value.strip().upper()


class TradeResponse(BaseModel):
    """Result of a filled trade."""

    model_config = ConfigDict(extra="forbid")

    ticker: str
    side: Literal["buy", "sell"]
    quantity: float
    price: float
    status: str = "filled"
    cash_balance: float | None = None
    total_value: float | None = None


class PortfolioPosition(BaseModel):
    """One position entry inside ``PortfolioResponse``."""

    model_config = ConfigDict(extra="forbid")

    ticker: str
    quantity: float
    avg_cost: float
    current_price: float
    unrealized_pnl: float
    change_percent: float


class PortfolioResponse(BaseModel):
    """``GET /api/portfolio`` response."""

    model_config = ConfigDict(extra="forbid")

    cash_balance: float
    total_value: float
    unrealized_pnl: float
    positions: list[PortfolioPosition] = Field(default_factory=list)


class HistoryPoint(BaseModel):
    """One timestamped portfolio value snapshot."""

    model_config = ConfigDict(extra="forbid")

    recorded_at: str
    total_value: float


class HistoryResponse(BaseModel):
    """``GET /api/portfolio/history`` response."""

    model_config = ConfigDict(extra="forbid")

    snapshots: list[HistoryPoint] = Field(default_factory=list)


class WatchlistItem(BaseModel):
    """One watchlist entry with live quote fields."""

    model_config = ConfigDict(extra="forbid")

    ticker: str
    price: float
    previous_price: float
    change: float
    change_percent: float


class WatchlistAddRequest(_TickerNormalizingModel):
    """``POST /api/watchlist`` payload."""

    ticker: str = Field(..., min_length=1)

    @field_validator("ticker")
    @classmethod
    def _upper_ticker(cls, value: str) -> str:
        return value.strip().upper()


class ChatRequest(BaseModel):
    """``POST /api/chat`` payload."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    """``POST /api/chat`` response."""

    model_config = ConfigDict(extra="forbid")

    reply: str
    actions: list[dict[str, Any]] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """``GET /api/health`` response — serializes as ``{"status": "ok"}``."""

    status: Literal["ok"] = "ok"