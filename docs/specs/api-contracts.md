# FinAlly — API Contracts Specification

This document defines the canonical HTTP REST and SSE endpoints and Pydantic schema contracts for **FinAlly**. It is linked from [SPEC.md](../../SPEC.md).

## 1. Canonical Route Table (Authoritative — Verbatim)

No aliases, renamed paths, or undocumented convenience routes are permitted.

### Market Data
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stream/prices` | SSE stream of live price updates |

### Portfolio
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/portfolio` | Current positions, cash balance, total value, unrealized P&L |
| POST | `/api/portfolio/trade` | Execute a trade: `{ticker, quantity, side}` |
| GET | `/api/portfolio/history` | Portfolio value snapshots over time (for P&L chart) |

### Watchlist
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/watchlist` | Current watchlist tickers with latest prices |
| POST | `/api/watchlist` | Add a ticker: `{ticker}` |
| DELETE | `/api/watchlist/{ticker}` | Remove a ticker |

### Chat
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/chat` | Send a message, receive complete JSON response (message + executed actions) |

### System
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Read-only health check (for Docker/deployment) |

### Static Frontend
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Serves exported `finally/frontend/out/index.html` (returns 503 diagnostic error if missing; never a placeholder) |

## 2. Schema Ownership (`finally/backend/app/api/schemas.py`)

- `finally/backend/app/api/schemas.py` is the single source of truth for request/response Pydantic models:
  - Trade request (`{ticker, quantity, side}` where `side` is `"buy"` or `"sell"` and `quantity > 0`) and trade execution response.
  - Portfolio summary response (cash balance, total value, unrealized P&L, list of positions with ticker, quantity, avg cost, current price, unrealized P&L, % change).
  - Portfolio history response (timestamped `total_value` snapshots).
  - Watchlist item (ticker, price, previous price, change, change percent) and add-ticker request (`{ticker}`).
  - Chat request (`{message}`) and chat response (natural-language reply text + list of executed actions/trade fills).
  - Health response (`{"status": "ok"}`).
- Invalid trade requests (insufficient cash, selling more than owned, invalid quantity/side) return a 4xx status with an explanatory error message and do not mutate state.
- Duplicate watchlist adds are rejected or handled cleanly without creating duplicates.
