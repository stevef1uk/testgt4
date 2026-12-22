# Implementation plan

Phase: `database-portfolio-engine` (Database & Portfolio Engine). Scope is limited to the 10 required_files for this phase. Later phases own their own beads.

## Execution order

Open implement beads run first, in dependency order. Closed beads are already green and follow, so they are not reopened.

1. fin-u8a (db package marker)
2. fin-wn4 (API schemas)
3. fin-pkh (portfolio package marker)
4. fin-nfq (portfolio routes; depends on schemas and engine)
5. fin-1lq, fin-f91, fin-8x5, fin-t3i (closed; verified green)
6. fin-chp, fin-lv4 (closed; verified green)

## Shared verification gate

Every bead's Verify is the phase gate, run from `finally/backend`:

`cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

The phase gate also checks that `finally/backend/app/main.py` contains `init_db` and `record_snapshot` (startup wiring owned by this phase, via lazy imports inside the lifespan hook).

## Bead map

### fin-u8a: finally/backend/app/db/__init__.py
- Scope: package marker for `finally/backend/app/db/`. No behaviour beyond making the package importable.
- Architecture: `finally/backend/app/db/__init__.py` is the db package marker (database-portfolio-engine section).
- Interfaces: none beyond package import; `connection.py` symbols are re-exported only if architecture requires it.
- Depends on: <none>
- Consumed by: finally/backend/app/db/connection.py, finally/backend/app/portfolio/repository.py
- Acceptance:
  - File exists at `finally/backend/app/db/__init__.py` and imports cleanly.
  - Does not import `app.main`, `app.portfolio`, or `app.api` (no import cycle).
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-wn4: finally/backend/app/api/schemas.py
- Scope: Pydantic models for the portfolio and watchlist contracts.
- Architecture: models `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`, `WatchlistItem`, `WatchlistAddRequest`, `ChatRequest`, `ChatResponse`, `HealthResponse`.
- Interfaces: exactly these class names. `TradeRequest` carries `ticker`, `quantity`, `side` (`buy` or `sell`). `ChatResponse` shape is `{"reply": str, "actions": [...]}`.
- Depends on: <none>
- Consumed by: finally/backend/app/api/routes_portfolio.py (and later route modules)
- Acceptance:
  - `TradeRequest` rejects a non-positive quantity and a side other than buy or sell (422 through FastAPI).
  - `PortfolioResponse` exposes positions, cash balance, total value, and unrealized P&L as named in SPEC.
  - `HistoryResponse` exposes a list of timestamped portfolio value snapshots.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-pkh: finally/backend/app/portfolio/__init__.py
- Scope: package marker for `finally/backend/app/portfolio/`.
- Architecture: portfolio package exposes repository, engine, and snapshots modules.
- Interfaces: none beyond package import.
- Depends on: <none>
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py
- Acceptance:
  - File exists at `finally/backend/app/portfolio/__init__.py` and imports cleanly.
  - No import of `app.main` or `app.api` (no cycle).
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-nfq: finally/backend/app/api/routes_portfolio.py
- Scope: REST routes for portfolio state, trades, and history.
- Architecture: `GET /api/portfolio`, `POST /api/portfolio/trade` (body `{ticker, quantity, side}`), `GET /api/portfolio/history`.
- Interfaces: router exported as `router`; handlers delegate to `execute_trade` (finally/backend/app/portfolio/engine.py) and repository reads (finally/backend/app/portfolio/repository.py). Route handlers contain no SQL.
- Depends on: finally/backend/app/api/schemas.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/repository.py
- Consumed by: finally/backend/app/api/__init__.py (router registration)
- Acceptance:
  - `GET /api/portfolio` returns 200 with cash `10000.0` on a fresh database and a `PortfolioResponse` shape.
  - `POST /api/portfolio/trade` buy with sufficient cash returns 200 and a `TradeResponse`; a follow-up `GET /api/portfolio` shows the new position and reduced cash.
  - Invalid trades (insufficient cash, overselling, unknown quantity) return 4xx and leave cash and positions unchanged.
  - `GET /api/portfolio/history` returns snapshots in time order and includes one snapshot after each successful trade.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection and lazy initialisation from `schema.sql` and `seed.py`.
- Architecture: `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None`.
- Interfaces: `get_connection(path)` returns a connection with row access; `init_db(path)` applies `schema.sql` and seeds user `default` with cash `10000.0` and ten watchlist tickers, idempotently.
- Depends on: finally/backend/app/db/__init__.py, finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/main.py (lifespan)
- Acceptance:
  - `init_db` on an empty path creates six tables and seeds `$10,000` cash.
  - Calling `init_db` twice does not duplicate seed rows.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: CRUD for profile, positions, trades, snapshots, watchlist, and chat messages.
- Architecture: CRUD functions only. Validation belongs to the engine; SQL lives here.
- Interfaces: functions for each table (profile read and cash update, position read, upsert and delete, trade insert and list, snapshot insert and list, watchlist read, add, and remove, chat message insert and list).
- Depends on: finally/backend/app/db/connection.py, finally/backend/app/db/__init__.py
- Consumed by: finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/api/routes_portfolio.py
- Acceptance:
  - Position upsert updates quantity and average cost without duplicate rows per ticker.
  - Snapshot insert and list return rows in timestamp order.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: market-order trade engine.
- Architecture: `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`.
- Interfaces: returns `TradeResult` (ok flag, fill price, resulting cash and position, or rejection detail). Buy and sell use current price from `cache`.
- Depends on: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/snapshots.py
- Consumed by: finally/backend/app/api/routes_portfolio.py, finally/backend/app/llm/chat_service.py (later phase)
- Acceptance:
  - Buy with sufficient cash reduces cash by quantity times fill price (zero fees).
  - Weighted average cost on a second buy of the same ticker is the blended cost of both lots.
  - Sell reduces quantity and realises P&L against average cost; selling more than held is rejected with no state change.
  - Buy exceeding available cash is rejected with no state change.
  - A post-trade snapshot is recorded after each successful trade.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: portfolio value snapshots.
- Architecture: `def record_snapshot(repo, cache) -> float`.
- Interfaces: computes total value (cash plus marked-to-market positions from `cache`), persists a snapshot through `repo`, and returns the total value.
- Depends on: finally/backend/app/portfolio/repository.py
- Consumed by: finally/backend/app/portfolio/engine.py, finally/backend/app/main.py (30s lifespan loop)
- Acceptance:
  - With no positions, total value equals cash.
  - With positions, total value equals cash plus quantity times cached price per position.
  - Returned value matches the value persisted in the snapshot row.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`

### fin-chp: finally/backend/tests/test_portfolio.py
- Scope: unit tests for repository, engine, and snapshots behaviour.
- Architecture: buy and sell math, P&L, rejection of insufficient cash and overselling, snapshot recording.
- Interfaces: tests import only the modules listed in this phase.
- Depends on: finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/portfolio/repository.py
- Consumed by: phase gate command
- Acceptance:
  - Covers weighted average cost, realised and unrealised P&L, insufficient-cash rejection, oversell rejection, and snapshot values.
  - No trivial always-pass tests (no `assert True` and no import-only tests).
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-lv4: finally/backend/tests/test_portfolio_api.py
- Scope: HTTP tests for the portfolio routes.
- Architecture: status codes and response shapes for `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`.
- Interfaces: uses FastAPI TestClient against the app factory.
- Depends on: finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/schemas.py
- Consumed by: phase gate command
- Acceptance:
  - Buy then sell round trip updates `GET /api/portfolio` and adds history points.
  - Invalid trade returns 4xx and leaves state unchanged.
  - Response bodies match the schema names in architecture.md.
  - Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

## Future considerations

- None for this phase. Watchlist routes, the LLM assistant, and frontend portfolio components belong to later phases.
