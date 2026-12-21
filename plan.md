# Implementation plan — Database & Portfolio Engine (`database-portfolio-engine`)

Active phase only: the 10 `required_files` below. Later phases (watchlist routes, frontend, chat, e2e) add their own beads; nothing in this plan creates them.

Phase verify gate (shared by the tests below):
`test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)`

## Bead map

### fin-3h4: finally/backend/app/db/__init__.py
- Scope: Package marker for the `app.db` package so `finally/backend/app/db/` is importable; exposes the package without duplicating schema/seed logic already delivered in `schema.sql` and `seed.py`.
- Architecture: Module ownership table — `finally/backend/app/db/__init__.py` is the package marker for `finally/backend/app/db/`; `db/connection.py` helpers are owned by this phase.
- Interfaces: package-only module (no business rules). Existing `app.db.schema.sql` and `app.db.seed` remain the owners of schema text and seed data.
- Depends on: `<none>`
- Consumed by: `finally/backend/app/db/connection.py`, `finally/backend/app/portfolio/repository.py`
- Acceptance:
  - File exists at `finally/backend/app/db/__init__.py`; `from app.db import ...` imports cleanly under `finally/backend`.
  - No stubbed/placeholder logic inside; no duplicate of `schema.sql` or `seed.py` contents.
  - Does not import `connection.py` at module import time (keeps layering `__init__` → nothing).
- Verify: `(cd finally/backend && uv run python -c "import app.db")`

### fin-wru: finally/backend/app/db/connection.py
- Scope: SQLite connection helper and lazy initialization — check for `finally/db/finally.db`; if missing or tables absent, create the schema from `schema.sql` and seed the default data (`users_profile` id=`default` cash `10000.0`; ten watchlist tickers `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`) with no manual migration step.
- Architecture: ownership table — `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None`; must not define business/trade rules. `docs/specs/database-and-portfolio.md` §1–§3.
- Interfaces:
  - `def get_connection(path) -> sqlite3.Connection`
  - `def init_db(path) -> None`
  - Uses `finally/backend/app/db/schema.sql` (already exists) and `finally/backend/app/db/seed.py` (already exists).
- Depends on: `finally/backend/app/db/__init__.py` (fin-3h4), `finally/backend/app/db/schema.sql`, `finally/backend/app/db/seed.py`
- Consumed by: `finally/backend/app/portfolio/repository.py` (fin-f91)
- Acceptance:
  - `get_connection(path)` returns a usable `sqlite3.Connection` for a fresh temp path and for an existing DB; no exception when `finally/db/` parent already exists.
  - `init_db(path)` is idempotent: calling it twice on the same file does not duplicate the default user profile or the ten seed watchlist rows.
  - Lazy init covers the 6 tables from `docs/specs/database-and-portfolio.md` §2 (`users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`) and the §3 seed data.
  - All tables carry the `user_id` column defaulting to `"default"` per SPEC; `trades.side` is `"buy"`/`"sell"`; `portfolio_snapshots` stores `total_value` + `recorded_at`.
  - `finally/db/finally.db` path resolution matches SPEC (create families created on demand when the DB file does not exist).
- Verify: `(cd finally/backend && uv run python -c "import app.db.connection as c; c.init_db('/tmp/fin_smoke.db'); c.init_db('/tmp/fin_smoke.db')")`

### fin-ej6: finally/backend/app/portfolio/__init__.py
- Scope: Package marker for `app.portfolio` holding repository, engine, and snapshot modules.
- Architecture: Phase description — "`finally/backend/app/portfolio/__init__.py` marks the package"; no business rules here.
- Interfaces: package-only module (no business rules).
- Depends on: `<none>`
- Consumed by: `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/portfolio/engine.py` (fin-8x5), `finally/backend/app/portfolio/snapshots.py` (fin-t3i), `finally/backend/app/api/routes_portfolio.py` (fin-4uy)
- Acceptance:
  - File exists at `finally/backend/app/portfolio/__init__.py`; `import app.portfolio` succeeds.
  - Contains no SQL, no trade math, no route definitions (ownership stays in the sibling modules).
- Verify: `(cd finally/backend && uv run python -c "import app.portfolio")`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: Repository layer encapsulating all SQLite CRUD for profile, positions, trades, snapshots, watchlist, and chat messages (docs/specs/database-and-portfolio.md §4 "Repository (`repository.py`)").
- Architecture: ownership table — "CRUD functions for profile, positions, trades, snapshots, watchlist, chat messages"; must not define validation/trade rules. Dependency: `repository.py: [db/connection.py, db/__init__.py]`.
- Interfaces: exposed CRUD functions used by the engine/snapshots/routes, including (from architecture) profile read/update for `cash_balance` (seed default `10000.0`), positions upsert/delete/list (`ticker`, `quantity`, `avg_cost`, `UNIQUE(user_id, ticker)`), trades append-only insert/list (`side`, `quantity`, `price`, `executed_at`), snapshots insert/list (`total_value`, `recorded_at`), watchlist list/add/remove, chat_messages insert/list.
- Depends on: `finally/backend/app/db/connection.py` (fin-wru), `finally/backend/app/db/__init__.py` (fin-3h4)
- Consumed by: `finally/backend/app/portfolio/engine.py` (fin-8x5), `finally/backend/app/portfolio/snapshots.py` (fin-t3i), `finally/backend/app/api/routes_portfolio.py` (fin-4uy)
- Acceptance:
  - All six tables are reachable through repository functions with no inline SQL outside this module and `db/`.
  - Position rows are one-per-ticker per user (`UNIQUE(user_id, ticker)`) and support fractional `quantity`.
  - Trade inserts are append-only: executing a trade never mutates an existing `trades` row.
  - `cash_balance` read/write touches `users_profile` for `id="default"`; default seed value `10000.0` is observable on a fresh DB.
  - Snapshot read returns timestamped `total_value` rows ordered chronologically for the history endpoint.
  - Watchlist and chat-message CRUD persist per `user_id` default `"default"`.
  - No validation/trade decision logic inside this file (buy/sell checks live in `engine.py`).
- Verify: `(cd finally/backend && uv run python -m compileall -q app/portfolio/repository.py)`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: Market-order trade engine — instant fill at current price from `PriceCache`, zero fees, no confirmation; buy validation (reject non-positive quantity, unknown/unpriced ticker, cost > `cash_balance`, all 4xx with state unchanged) updating weighted `avg_cost` and decrementing `cash_balance`; sell validation (reject non-positive quantity or quantity > owned — **no short selling**, 4xx, state unchanged) incrementing `cash_balance`, reducing quantity and deleting the position row at zero.
- Architecture: ownership table — `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`; must not define SQL statements (all SQL goes through `repository.py`). `docs/specs/database-and-portfolio.md` §4.
- Interfaces: `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`; `TradeResult` carries the fill outcome used by the trade route (executed ticker/side/quantity/price, or a rejected result mapping to a 4xx error).
- Depends on: `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/market/cache.py` (`PriceCache`)
- Consumed by: `finally/backend/app/api/routes_portfolio.py` (fin-4uy), `finally/backend/app/portfolio/snapshots.py` (fin-t3i, post-trade snapshot), `finally/backend/app/llm/` (later phase)
- Acceptance:
  - Buy of a valid ticker at price `p` decrements `cash_balance` by `quantity * p` with zero fees and creates/increases the position.
  - Weighted average cost: buying 2 @ 10 then 2 @ 20 yields `avg_cost = 15.0`; quantity accumulates to 4.
  - Buy rejected (4xx outcome) when `quantity <= 0`, ticker unknown/unpriced in the cache, or cost exceeds `cash_balance`; cash and positions are unchanged after rejection.
  - Sell rejected (4xx outcome) when `quantity <= 0` or `quantity` exceeds the owned position (no short selling); state unchanged.
  - Sell of a held position increases `cash_balance` by `quantity * price`, reduces position quantity, and removes the position row when the quantity reaches zero.
  - Trade history row is recorded for each filled trade; no row is written on rejection.
  - Zero SQL inside this module — persistence goes through the repository argument.
  - P&L is computed from current cache prices (`quantity * price` vs `avg_cost`).
- Verify: `(cd finally/backend && uv run python -m compileall -q app/portfolio/engine.py)`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: Portfolio snapshot recorder — computes `total_value = cash_balance + sum(position.quantity * current_price)` and writes to `portfolio_snapshots`; called on every trade and by the 30-second periodic background task.
- Architecture: ownership table — `def record_snapshot(repo, cache) -> float`; must not define trade logic. `docs/specs/database-and-portfolio.md` §4.
- Interfaces: `def record_snapshot(repo, cache) -> float`; reads positions/profile through the repository and current prices through `PriceCache`.
- Depends on: `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/market/cache.py` (`PriceCache`)
- Consumed by: `finally/backend/app/api/routes_portfolio.py` (fin-4uy), `finally/backend/app/portfolio/engine.py` (fin-8x5, post-trade snapshot), the 30s snapshot loop (background task wiring)
- Acceptance:
  - With `cash_balance = 9000` and one position of 10 shares priced at 100, `record_snapshot` returns `10000.0`.
  - Return value equals the value persisted to `portfolio_snapshots.total_value` with a `recorded_at` ISO timestamp.
  - Empty portfolio snapshot equals the cash balance (no positions).
  - Uses only repository CRUD and the price cache — no raw SQL, no trade execution.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/portfolio/snapshots.py)`

### fin-bkr: finally/backend/app/api/schemas.py
- Scope: Single source of truth for request/response Pydantic models (docs/specs/api-contracts.md §2).
- Architecture: ownership table — Pydantic models: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`, `WatchlistItem`, `WatchlistAddRequest`, `ChatRequest`, `ChatResponse`, `HealthResponse`; must not define route handlers.
- Interfaces: `TradeRequest` (`ticker`, `quantity > 0`, `side` in `"buy"`/`"sell"`), `TradeResponse`, `PortfolioResponse` (cash balance, total value, unrealized P&L, list of positions with ticker, quantity, avg cost, current price, unrealized P&L, % change), `HistoryResponse` (timestamped `total_value` snapshots), `WatchlistItem` (ticker, price, previous price, change, change percent), `WatchlistAddRequest` (`ticker`), `ChatRequest` (`message`), `ChatResponse` (reply text + list of executed actions/trade fills), `HealthResponse` (`{"status": "ok"}`).
- Depends on: `<none>`
- Consumed by: `finally/backend/app/api/routes_portfolio.py` (fin-4uy), later-phase watchlist/chat routes
- Acceptance:
  - All nine models named in the architecture exist and import from `app.api.schemas`.
  - `TradeRequest` rejects `quantity <= 0` and `side` outside `{"buy","sell"}` at validation time (4xx for invalid payloads).
  - Position entry in `PortfolioResponse` carries ticker, quantity, avg cost, current price, unrealized P&L, and % change.
  - History entry carries a timestamp and `total_value`.
  - `HealthResponse` serializes as `{"status": "ok"}`.
  - No route handlers or SQL in this module.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/api/schemas.py)`

### fin-4uy: finally/backend/app/api/routes_portfolio.py
- Scope: Portfolio router implementing exactly the canonical routes `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` — no aliases or extra convenience routes. Responses use `app.api.schemas` models; trade rejections return 4xx with an explanatory error and do not mutate state.
- Architecture: HTTP canonical route table (verbatim) + `docs/specs/api-contracts.md` §1–§2; router registered from `finally/backend/app/api/__init__.py` (existing module) on the FastAPI app.
- Interfaces: `GET /api/portfolio` → `PortfolioResponse`; `POST /api/portfolio/trade` (body `TradeRequest`) → `TradeResponse`; `GET /api/portfolio/history` → `HistoryResponse`. Delegates trading to `execute_trade(repo, cache, ticker, quantity, side)` and valuation to the repository/snapshot helpers.
- Depends on: `finally/backend/app/api/schemas.py` (fin-bkr), `finally/backend/app/portfolio/engine.py` (fin-8x5), `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/portfolio/snapshots.py` (fin-t3i)
- Consumed by: `finally/backend/app/api/__init__.py` (router registration), `finally/backend/tests/test_portfolio_api.py` (fin-xyf)
- Acceptance:
  - Exactly three routes exist with the canonical paths `/api/portfolio`, `/api/portfolio/trade`, `/api/portfolio/history` (matching method GET/POST/GET).
  - `GET /api/portfolio` returns cash balance, total value, unrealized P&L, and the positions list computed with live cache prices.
  - `POST /api/portfolio/trade` with a valid body fills at the cached price, returns the trade response, and records a post-trade snapshot.
  - Insufficient cash, selling more than owned, invalid quantity, or unknown ticker returns 4xx with a non-empty error message and leaves cash/positions unchanged.
  - `GET /api/portfolio/history` returns timestamped `total_value` snapshots.
  - Router obtains its repository/cache through the app wiring; no duplicate SQL or trade-math logic inside the handlers.
- Verify: `(cd finally/backend && uv run python -c "import app.api.routes_portfolio")`

### fin-chp: finally/backend/tests/test_portfolio.py
- Scope: Backend unit tests for the portfolio engine, repository, snapshots, and DB lazy init/seed behavior.
- Architecture: `finally/backend/tests/test_portfolio.py` — buy and sell math, P&L, rejection of insufficient cash and overselling, snapshot recording (architecture line on test ownership); docs/specs/testing-and-e2e.md backend unit-test rules.
- Interfaces: pytest tests using `app.portfolio.engine.execute_trade`, `app.portfolio.snapshots.record_snapshot`, `app.portfolio.repository` CRUD, `app.db.connection.init_db`/`get_connection`, and `app.market.cache.PriceCache` with a temp SQLite path.
- Depends on: `finally/backend/app/portfolio/engine.py` (fin-8x5), `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/portfolio/snapshots.py` (fin-t3i), `finally/backend/app/db/connection.py` (fin-wru), `finally/backend/app/portfolio/__init__.py` (fin-ej6), `finally/backend/app/db/__init__.py` (fin-3h4)
- Consumed by: phase verify gate and `finally/backend/tests/test_portfolio_api.py` (fin-xyf)
- Acceptance:
  - Tests prove lazy init is idempotent and seed data is `$10,000` cash + ten watchlist tickers.
  - Tests prove buy math with zero fees and weighted average cost (`avg_cost = 15.0` for 2@10 + 2@20).
  - Tests prove buy rejection on non-positive quantity, unknown/unpriced ticker, and cost exceeding cash — cash and positions unchanged.
  - Tests prove sell math, position removal at zero quantity, and rejection of overselling/non-positive quantity (no short selling).
  - Tests prove `record_snapshot` returns `cash + sum(quantity * price)` and persists a matching row; post-trade snapshot is recorded.
  - No trivial always-pass tests; each case asserts concrete values and failure states.
- Verify: `(cd finally/backend && uv run pytest tests/test_portfolio.py -q)`

### fin-xyf: finally/backend/tests/test_portfolio_api.py
- Scope: FastAPI TestClient tests for the portfolio routes and Pydantic contracts.
- Architecture: tests for `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` and `app.api.schemas` validation behavior; docs/specs/api-contracts.md §2.
- Interfaces: TestClient over the app with a temp DB and populated `PriceCache`; payloads/assertions against `TradeRequest`, `PortfolioResponse`, `TradeResponse`, `HistoryResponse`.
- Depends on: `finally/backend/app/api/routes_portfolio.py` (fin-4uy), `finally/backend/app/api/schemas.py` (fin-bkr), `finally/backend/app/portfolio/engine.py` (fin-8x5), `finally/backend/app/portfolio/snapshots.py` (fin-t3i), `finally/backend/app/portfolio/repository.py` (fin-f91), `finally/backend/app/db/connection.py` (fin-wru)
- Consumed by: phase verify gate and later phase `finally/backend/tests/test_trading_flow.py`
- Acceptance:
  - `GET /api/portfolio` returns cash, total value, unrealized P&L, and positions list.
  - `POST /api/portfolio/trade` buy and sell happy paths return 200 with the trade response and update subsequent portfolio reads.
  - Insufficient cash and selling more than owned return 4xx with an explanatory `detail`/error message and leave portfolio state unchanged.
  - Invalid quantity (0 or negative) and invalid `side` return 4xx.
  - `GET /api/portfolio/history` returns timestamped `total_value` entries after trades/snapshots.
  - Assertions check real payload values (not just status codes); no trivial always-pass tests.
- Verify: `(cd finally/backend && uv run pytest tests/test_portfolio_api.py -q)`

## Queue order notes

The whole phase starts from missing files (`finally/backend/app/db/__init__.py` … `tests/test_portfolio_api.py`), so the bead map above is the execution order: package markers and `db/connection.py` first, then repository → engine/snapshots → schemas → routes → unit tests. Each bead's `Verify` is a subset of the shared phase gate, so a bead cannot close while an earlier dependency is still red.

## Future considerations (not part of this phase's beads)

- Logging/observability around trade rejections is not required by SPEC and must not be added to these beads.
- Watchlist/chat routes, frontend components, and E2E specs belong to later active phases and are intentionally absent here.
