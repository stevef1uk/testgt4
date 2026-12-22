# Implementation plan — database-portfolio-engine

## Scope

Active phase `database-portfolio-engine` covers exactly the 10 `required_files` below. Earlier phases (`core-market-infrastructure`) are complete and are consumed, not re-planned. Later phases (`watchlist-market-ui`, `portfolio-visualisation-trading`) get their own beads.

Phase gate (qa_verify_command): `grep -q "init_db" finally/backend/app/main.py` and `grep -q "record_snapshot" finally/backend/app/main.py`, all 10 files present, and `uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`.

## Bead map

### fin-u8a: finally/backend/app/db/__init__.py
- Scope: package marker for `app.db`. No imports, no logic.
- Architecture: Database & Portfolio Engine; `finally/backend/app/db/__init__.py` marks the `db` package.
- Interfaces: none.
- Depends on: <none>
- Consumed by: fin-1lq (`finally/backend/app/db/connection.py`), fin-f91 (`finally/backend/app/portfolio/repository.py`).
- Acceptance: module imports cleanly; `import app.db` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.db"`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection and lazy schema init from `finally/backend/app/db/schema.sql` and `finally/backend/app/db/seed.py`.
- Architecture: `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None`. No business rules here.
- Interfaces: `get_connection(path)`, `init_db(path)`.
- Depends on: fin-u8a (`finally/backend/app/db/__init__.py`).
- Consumed by: fin-f91 (`finally/backend/app/portfolio/repository.py`), `finally/backend/app/main.py` lifespan hook (`init_db`).
- Acceptance: `init_db` creates the six tables and seeds user `default` with cash 10000.0 and ten watchlist tickers; running it twice does not duplicate seed rows; `get_connection` returns a connection with row access by column name.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-pkh: finally/backend/app/portfolio/__init__.py
- Scope: package marker for `app.portfolio`. No imports, no logic.
- Architecture: repository, engine and snapshot modules live beside it.
- Interfaces: none.
- Depends on: <none>
- Consumed by: fin-f91, fin-8x5, fin-t3i.
- Acceptance: `import app.portfolio` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.portfolio"`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: SQL CRUD for profile, positions, trades, snapshots, watchlist and chat messages. No validation.
- Architecture: CRUD functions for the six tables, using `get_connection` from `app.db.connection`.
- Interfaces: profile read/update (cash), positions list and upsert, trade insert, snapshot insert and history list, watchlist list/insert/delete, chat message insert.
- Depends on: fin-1lq (`finally/backend/app/db/connection.py`), fin-u8a.
- Consumed by: fin-8x5 (`engine.py`), fin-t3i (`snapshots.py`), fin-nfq (`routes_portfolio.py`).
- Acceptance: insert and read round-trip for each table; positions upsert updates quantity and average cost; no SQL appears in engine or routes.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: market-order trade validation and weighted average cost. Zero fees, no short selling.
- Architecture: `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`; post-trade snapshot is taken inside this call.
- Interfaces: `execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`.
- Depends on: fin-f91 (`repository.py`), fin-t3i (`snapshots.py`), `finally/backend/app/market/cache.py` (`PriceCache.get`).
- Consumed by: fin-nfq (`routes_portfolio.py`).
- Acceptance: buy reduces cash by quantity times price and updates weighted average cost; sell reduces quantity and realises P&L; buy with insufficient cash is rejected and leaves state unchanged; selling more than owned is rejected and leaves state unchanged; a snapshot is recorded after each successful trade.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: total portfolio value and snapshot persistence. Called post-trade and by the 30s background loop.
- Architecture: `def record_snapshot(repo, cache) -> float`; total equals cash plus the sum of quantity times current price.
- Interfaces: `record_snapshot(repo, cache) -> float`.
- Depends on: fin-f91 (`repository.py`), `finally/backend/app/market/cache.py`.
- Consumed by: fin-8x5 (`engine.py`), `finally/backend/app/main.py` lifespan 30s loop.
- Acceptance: a snapshot row is inserted with the computed total; positions with no cached price are excluded from the valuation rather than crashing.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-wn4: finally/backend/app/api/schemas.py
- Scope: Pydantic request and response models only.
- Architecture: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`. Watchlist and chat models belong to later phases.
- Interfaces: `TradeRequest{ticker, quantity, side}`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`.
- Depends on: <none>
- Consumed by: fin-nfq (`routes_portfolio.py`), fin-ufq (`test_portfolio_api.py`).
- Acceptance: `TradeRequest` rejects a missing ticker, a non-positive quantity and an unknown side with a validation error.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-nfq: finally/backend/app/api/routes_portfolio.py
- Scope: three portfolio routes. Business rules stay in the engine.
- Architecture: `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`, verbatim from the SPEC table.
- Interfaces: `router` (APIRouter) exposing the three routes.
- Depends on: fin-8x5 (`engine.py`), fin-t3i (`snapshots.py`), fin-f91 (`repository.py`), fin-wn4 (`schemas.py`).
- Consumed by: `finally/backend/app/api/__init__.py` (router registration).
- Acceptance: trade returns 200 with a `TradeResponse` on success and 4xx on rejection; portfolio response includes cash, positions, total value and unrealized P&L; history returns snapshots in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-9ak: finally/backend/tests/test_portfolio.py
- Scope: unit tests for repository, engine and snapshot behaviour.
- Architecture: buy and sell math, weighted average cost, rejection of insufficient cash and overselling, snapshot recording.
- Interfaces: consumes `repository`, `engine.execute_trade`, `snapshots.record_snapshot`.
- Depends on: fin-f91, fin-8x5, fin-t3i, fin-1lq.
- Consumed by: phase gate.
- Acceptance: a buy then partial sell gives the expected cash, quantity and average cost; overselling raises a rejection and leaves cash and positions unchanged; a trade records exactly one snapshot.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-ufq: finally/backend/tests/test_portfolio_api.py
- Scope: HTTP-level tests for the three portfolio routes.
- Architecture: status codes, response shapes, error handling for trade and history.
- Interfaces: consumes `routes_portfolio.router` through the FastAPI TestClient.
- Depends on: fin-nfq, fin-wn4.
- Consumed by: phase gate.
- Acceptance: POST trade with insufficient cash returns 4xx; GET portfolio returns the documented shape; GET history returns a list.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

## Ordering

Dependency order is authoritative: db/__init__ and portfolio/__init__ first, then connection, repository, schemas, snapshots, engine, routes, then the two test files. Open test beads fin-9ak and fin-ufq are the remaining debt and close last because they depend on the modules above.

## Future considerations

Watchlist routes and chat schemas belong to later phases and are intentionally not in this plan.
