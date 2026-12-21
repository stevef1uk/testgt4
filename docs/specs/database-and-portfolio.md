# FinAlly — Database & Portfolio Engine Specification

This document specifies the SQLite schema, lazy initialization, seed data, and portfolio/trading engine for **FinAlly**. It is linked from [SPEC.md](../../SPEC.md).

## 1. SQLite with Lazy Initialization

Owned by `finally/backend/app/db/` (`schema.sql`, `seed.py`, `connection.py`):

- The backend checks for `finally/db/finally.db` on startup (or first request). If the file does not exist or tables are missing, it creates the schema and seeds default data automatically.
- No separate migration step or manual database setup is required.
- Fresh Docker volumes start with a clean, seeded database automatically.

## 2. Schema (`finally/backend/app/db/schema.sql`)

All tables include a `user_id` column defaulting to `"default"` to support future multi-user extension without schema migration.

### `users_profile` — User state (cash balance)
- `id` TEXT PRIMARY KEY (default: `"default"`)
- `cash_balance` REAL (default: `10000.0`)
- `created_at` TEXT (ISO timestamp)

### `watchlist` — Watched tickers
- `id` TEXT PRIMARY KEY (UUID)
- `user_id` TEXT (default: `"default"`)
- `ticker` TEXT
- `added_at` TEXT (ISO timestamp)
- `UNIQUE(user_id, ticker)`

### `positions` — Current holdings (one row per ticker per user)
- `id` TEXT PRIMARY KEY (UUID)
- `user_id` TEXT (default: `"default"`)
- `ticker` TEXT
- `quantity` REAL (fractional shares supported)
- `avg_cost` REAL
- `updated_at` TEXT (ISO timestamp)
- `UNIQUE(user_id, ticker)`

### `trades` — Trade history (append-only log)
- `id` TEXT PRIMARY KEY (UUID)
- `user_id` TEXT (default: `"default"`)
- `ticker` TEXT
- `side` TEXT (`"buy"` or `"sell"`)
- `quantity` REAL (fractional shares supported)
- `price` REAL
- `executed_at` TEXT (ISO timestamp)

### `portfolio_snapshots` — Portfolio value over time (for P&L chart)
- `id` TEXT PRIMARY KEY (UUID)
- `user_id` TEXT (default: `"default"`)
- `total_value` REAL
- `recorded_at` TEXT (ISO timestamp)
- Recorded every **30 seconds** by a background task and **immediately after each trade execution**.

### `chat_messages` — Conversation history with LLM
- `id` TEXT PRIMARY KEY (UUID)
- `user_id` TEXT (default: `"default"`)
- `role` TEXT (`"user"` or `"assistant"`)
- `content` TEXT
- `actions` TEXT (JSON — trades executed, watchlist changes made; `NULL` for user messages)
- `created_at` TEXT (ISO timestamp)

## 3. Default Seed Data (`finally/backend/app/db/seed.py`)

- One user profile: `id="default"`, `cash_balance=10000.0`.
- Ten watchlist entries: `AAPL`, `GOOGL`, `MSFT`, `AMZN`, `TSLA`, `NVDA`, `META`, `JPM`, `V`, `NFLX`.

## 4. Portfolio & Trading Engine (`finally/backend/app/portfolio/`)

- **Market orders only**: instant fill at current price from `PriceCache`, zero fees, no confirmation dialog.
- **Buy validation**: rejects orders with non-positive quantity, unknown/unpriced ticker, or cost exceeding `cash_balance` (returns 4xx error; cash and positions remain unchanged). Updates weighted average cost (`avg_cost`) and decrements `cash_balance`.
- **Sell validation**: rejects orders with non-positive quantity or quantity exceeding owned position (**no short selling**; selling more than owned is rejected with 4xx error and leaves state unchanged). Increments `cash_balance`, reduces position quantity, and removes the position row when quantity reaches zero.
- **Snapshots (`snapshots.py`)**: computes `total_value = cash_balance + sum(position.quantity * current_price)` and writes to `portfolio_snapshots` on every trade and on a 30-second periodic background task.
- **Repository (`repository.py`)**: encapsulates all SQLite CRUD for profile, positions, trades, snapshots, watchlist, and chat messages.
