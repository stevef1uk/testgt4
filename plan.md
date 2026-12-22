# Implementation plan: database-portfolio-engine

Active phase: Database & Portfolio Engine (`database-portfolio-engine`). This plan covers only the ten paths in this phase's `required_files`. Watchlist routes belong to `watchlist-market-ui` and are out of scope here. Bead IDs below are the open or closed implement beads reported by `bd list --limit=0 in this session. Do not create duplicates.

## Phase verification gate

The phase is complete only when every command below passes from town root:

- `grep -q "init_db" finally/backend/app/main.py`
- `grep -q "record_snapshot" finally/backend/app/main.py`
- `test -f finally/backend/app/db/__init__.py`
- `test -f finally/backend/app/db/connection.py`
- `test -f finally/backend/app/portfolio/__init__.py`
- `test -f finally/backend/app/portfolio/repository.py`
- `test -f finally/backend/app/portfolio/engine.py`
- `test -f finally/backend/app/portfolio/snapshots.py`
- `test -f finally/backend/app/api/schemas.py`
- `test -f finally/backend/app/api/routes_portfolio.py`
- `test -f finally/backend/tests/test_portfolio.py`
- `test -f finally/backend/tests/test_portfolio_api.py`
- `(cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)`

The lifespan hook in `finally/backend/app/main.py` must lazily import `init_db` from `app.db.connection` and `record_snapshot` from `app.portfolio.snapshots`, per architecture items 2 and 4. These are lazy imports inside the hook only. Do not add module-level imports of `app.db` or `app.portfolio` to `main.py`.

## Canonical routes served by this phase

| Method | Path | Owner file |
|--------|------|------------|
| GET | `/api/portfolio` | `finally/backend/app/api/routes_portfolio.py` |
| POST | `/api/portfolio/trade` | `finally/backend/app/api/routes_portfolio.py` |
| GET | `/api/portfolio/history` | `finally/backend/app/api/routes_portfolio.py` |

`routes_portfolio.py` registers only these three paths. It must not define `/api/watchlist` or `/api/watchlist/{ticker}`; those routes are owned by `finally/backend/app/api/routes_watchlist.py` in the `watchlist-market-ui` phase.

## Exact signatures (from architecture.md ownership table)

- `finally/backend/app/db/connection.py`: `get_connection(path) -> sqlite3.Connection`, `init_db(path) -> None`
- `finally/backend/app/portfolio/engine.py`: `execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`. The argument order is quantity before side. Do not reorder it.
- `finally/backend/app/portfolio/snapshots.py`: `compute_total_value(repo, cache) -> float`, `record_snapshot(repo, cache) -> float`
- `finally/backend/app/portfolio/repository.py`: CRUD only (profile, positions, trades, snapshots, watchlist, chat messages). No validation.
- `finally/backend/app/api/schemas.py`: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`

## Bead map

### fin-u8a: finally/backend/app/db/__init__.py
- Scope: Package marker for `app.db`. Imports nothing and defines no logic. `__all__` is empty.
- Architecture: database layer. `connection.py` owns SQLite helpers, `schema.sql` owns DDL, `seed.py` owns seed data.
- Interfaces: `__all__: list[str] = []`
- Depends on: <none>
- Consumed by: finally/backend/app/db/connection.py
- Acceptance: `app.db` imports cleanly; no eager import of `connection`, `schema` or `seed`.
- Verify: `cd finally/backend && uv run python -c "import app.db"`

### fin-pkh: finally/backend/app/portfolio/__init__.py
- Scope: Package marker for `app.portfolio`. Imports nothing and defines no logic.
- Architecture: portfolio layering. SQL CRUD lives in `repository.py`, trade math in `engine.py`, snapshots in `snapshots.py`.
- Interfaces: `__all__: list[str] = []`
- Depends on: <none>
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py
- Acceptance: `import app.portfolio` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.portfolio"`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection and initialisation. Creates the database file and parent directory, applies `schema.sql`, and seeds defaults on first run.
- Architecture: database-and-portfolio spec, section 1 (lazy initialisation).
- Interfaces: `get_connection(path) -> sqlite3.Connection` (row factory and foreign keys enabled); `init_db(path) -> None` (idempotent schema and seed).
- Depends on: finally/backend/app/db/__init__.py
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/main.py (lazy import in lifespan)
- Acceptance: `init_db(path)` is idempotent; a second call does not duplicate seed rows; the default `cash_balance` is `10000.0`; the ten default watchlist tickers are seeded once.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: SQL CRUD for cash balance, positions, trades, snapshots, watchlist and chat messages. No trade validation.
- Architecture: database-and-portfolio spec, section 4 (repository).
- Interfaces: `get_cash_balance()`, `list_positions()`, `insert_snapshot(total_value)`, plus trade insert and position upsert helpers.
- Depends on: finally/backend/app/db/connection.py, finally/backend/app/portfolio/__init__.py
- Consumed by: finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/api/routes_portfolio.py
- Acceptance: a position's quantity and average cost persist across reads; snapshots are ordered by `recorded_at`; read methods never mutate state.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: Portfolio valuation and snapshot recording. `total_value = cash_balance + sum(quantity * current_price)`. Positions without a cached price contribute nothing.
- Architecture: database-and-portfolio spec, section 4 (snapshots).
- Interfaces: `compute_total_value(repo, cache) -> float`, `record_snapshot(repo, cache) -> float`.
- Depends on: finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/portfolio/engine.py, finally/backend/app/main.py (lazy import in lifespan, 30s loop)
- Acceptance: `record_snapshot` persists a row with the computed total; a position missing from the cache is skipped; the total equals cash plus marked positions.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: Market-order trade validation and execution. Buys need sufficient cash. Sells need sufficient shares. Quantities must be positive. Prices come from the shared `PriceCache`. Zero fees.
- Architecture: database-and-portfolio spec, section 4 (trading engine).
- Interfaces: `execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`. Raises a validation error on rejection. Takes a snapshot after a successful trade.
- Depends on: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/__init__.py, finally/backend/app/portfolio/snapshots.py
- Consumed by: finally/backend/app/api/routes_portfolio.py
- Acceptance: buy with insufficient cash is rejected and leaves cash and positions unchanged; sell of more shares than held is rejected; a full sell removes the position row; a partial sell reduces quantity and keeps `avg_cost`; buys update weighted average cost; zero or negative quantity is rejected.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-wn4: finally/backend/app/api/schemas.py
- Scope: Pydantic request and response models for trade, portfolio and history endpoints. Field names match api-contracts.md. No watchlist models in this phase beyond what the portfolio response needs.
- Architecture: api-contracts spec, section 2 (schema ownership).
- Interfaces: `TradeRequest` (`ticker`, `quantity > 0`, `side` in buy or sell), `TradeResponse`, `PortfolioResponse` (cash balance, total value, unrealized P&L, positions), `HistoryResponse` (timestamped `total_value` snapshots).
- Depends on: finally/backend/app/portfolio/__init__.py
- Consumed by: finally/backend/app/api/routes_portfolio.py
- Acceptance: trade request rejects a missing ticker or a non-positive quantity; response field names match the contract.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-nfq: finally/backend/app/api/routes_portfolio.py
- Scope: HTTP routes for `GET /api/portfolio`, `POST /api/portfolio/trade` and `GET /api/portfolio/history` only. Routes delegate to repository, engine and snapshot modules and do not embed SQL or trade math.
- Architecture: api-contracts spec, section 1 (portfolio routes).
- Interfaces: `router` (FastAPI `APIRouter`) with the three paths above, reading the cache from `request.app.state.price_cache` and the repository from `request.app.state`.
- Depends on: finally/backend/app/api/schemas.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/portfolio/repository.py
- Consumed by: finally/backend/app/main.py
- Acceptance: a successful trade returns 200 with the updated portfolio; an invalid trade (insufficient cash, overselling, bad quantity or side) returns 4xx and changes nothing; `GET /api/portfolio` returns positions, cash and total value; `GET /api/portfolio/history` returns snapshots in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-chp: finally/backend/tests/test_portfolio.py
- Scope: Unit tests for repository, engine and snapshot modules using a temporary SQLite database and a stub price cache.
- Architecture: testing-and-e2e spec, backend unit tests.
- Interfaces: pytest fixtures for a temp database and a stub cache.
- Depends on: finally/backend/app/db/connection.py, finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py
- Consumed by: <none>
- Acceptance: each trade rule has a passing test (buy math, sell math, insufficient cash, overselling, full close, partial close); snapshot total equals cash plus marked positions; `init_db` idempotency is covered.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-lv4: finally/backend/tests/test_portfolio_api.py
- Scope: API tests for `GET /api/portfolio`, `POST /api/portfolio/trade` and `GET /api/portfolio/history` using the FastAPI test client. Watchlist endpoints are not tested here.
- Architecture: testing-and-e2e spec, backend API tests.
- Interfaces: test client fixture bound to the app.
- Depends on: finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/schemas.py
- Consumed by: <none>
- Acceptance: a buy then `GET /api/portfolio` shows the position; an invalid trade returns 4xx; history returns snapshots in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

## Queue order

Dependencies run first, and `fin-t3i` (snapshots) precedes `fin-8x5` (engine) because the engine depends on snapshots: fin-u8a, fin-pkh, fin-1lq, fin-f91, fin-t3i, fin-8x5, fin-wn4, fin-nfq, fin-chp, fin-lv4. Shared gate: `(cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)`.

## Future considerations

- Watchlist CRUD routes and tests belong to `watchlist-market-ui`.
- Watchlist-driven price streaming belongs to the market-data phase.
- LLM trade execution belongs to the `ai-trading-assistant` phase.
