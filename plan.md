# Implementation plan — database-portfolio-engine

## Scope

Active phase `database-portfolio-engine` covers exactly the 10 `required_files`. Earlier phases (`core-market-infrastructure`, `project-foundation-support`, `project-foundation`) are complete and consumed, not re-planned. Later phases (`watchlist-market-ui`, `portfolio-visualisation-trading`, and the rest) get their own beads and are out of scope here.

Phase gate (qa_verify_command, verbatim):

```
grep -q "init_db" finally/backend/app/main.py && grep -q "record_snapshot" finally/backend/app/main.py && test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)
```

The two `grep -q` checks cover the lifespan wiring in `finally/backend/app/main.py` (lazy `init_db` import and the 30s `record_snapshot` loop), which this phase owns per architecture HTTP + entrypoint integration items 2 and 4. `main.py` is not a `required_files` entry, so it has no bead; the grep checks verify it.

## Bead map

Open and in-progress debt first (execution queue), then already-green artifacts.

### fin-9ak: finally/backend/tests/test_portfolio.py
- Scope: unit tests for repository, engine and snapshot behaviour. Status: in progress.
- Architecture: buy and sell math, weighted average cost, rejection of insufficient cash and overselling, snapshot recording.
- Interfaces: consumes `repository`, `engine.execute_trade`, `snapshots.record_snapshot`.
- Depends on: fin-f91 (`finally/backend/app/portfolio/repository.py`), fin-8x5 (`finally/backend/app/portfolio/engine.py`), fin-t3i (`finally/backend/app/portfolio/snapshots.py`), fin-1lq (`finally/backend/app/db/connection.py`).
- Consumed by: phase gate.
- Acceptance: a buy then partial sell yields the expected cash, quantity and average cost; overselling raises a rejection and leaves cash and positions unchanged; a trade records exactly one snapshot; insufficient-cash buy is rejected with no state change.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-ufq: finally/backend/tests/test_portfolio_api.py
- Scope: HTTP-level tests for the three portfolio routes. Status: open.
- Architecture: status codes, response shapes, error handling for trade and history.
- Interfaces: consumes `routes_portfolio.router` through the FastAPI TestClient.
- Depends on: fin-nfq (`finally/backend/app/api/routes_portfolio.py`), fin-wn4 (`finally/backend/app/api/schemas.py`).
- Consumed by: phase gate.
- Acceptance: POST trade with insufficient cash returns 4xx; GET portfolio returns the documented shape (cash, positions, total value, unrealized P&L); GET history returns a list in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-nfq: finally/backend/app/api/routes_portfolio.py
- Scope: three portfolio routes. Business rules stay in the engine. Status: closed, green.
- Architecture: `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`, verbatim from the SPEC table.
- Interfaces: `router` (APIRouter) exposing the three routes.
- Depends on: fin-8x5, fin-t3i, fin-f91, fin-wn4.
- Consumed by: fin-ufq; `finally/backend/app/api/__init__.py` router registration.
- Acceptance: trade returns 200 with `TradeResponse` on success and 4xx on rejection; portfolio response includes cash, positions, total value and unrealized P&L; history returns snapshots in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-wn4: finally/backend/app/api/schemas.py
- Scope: Pydantic request and response models for this phase only. Status: closed, green.
- Architecture: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`. Watchlist and chat models belong to later phases.
- Interfaces: `TradeRequest{ticker, quantity, side}`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`.
- Depends on: none.
- Consumed by: fin-nfq, fin-ufq.
- Acceptance: `TradeRequest` rejects a missing ticker, a non-positive quantity and an unknown side with a validation error.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: market-order trade validation and weighted average cost. Zero fees, no short selling. Status: closed, green.
- Architecture: `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`; post-trade snapshot taken inside this call.
- Interfaces: `execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`.
- Depends on: fin-f91, fin-t3i, `finally/backend/app/market/cache.py` (`PriceCache.get`).
- Consumed by: fin-nfq, fin-9ak.
- Acceptance: buy reduces cash by quantity times price and updates weighted average cost; sell reduces quantity and realises P&L; insufficient-cash buy and oversell are rejected with state unchanged; a snapshot is recorded after each successful trade.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: total portfolio value and snapshot persistence, called post-trade and by the 30s background loop. Status: closed, green.
- Architecture: `def record_snapshot(repo, cache) -> float`; total equals cash plus the sum of quantity times current price.
- Interfaces: `record_snapshot(repo, cache) -> float`.
- Depends on: fin-f91, `finally/backend/app/market/cache.py`.
- Consumed by: fin-8x5, the `finally/backend/app/main.py` lifespan 30s loop.
- Acceptance: a snapshot row is inserted with the computed total; positions with no cached price are excluded from valuation rather than crashing.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: SQL CRUD for profile, positions, trades, snapshots, watchlist and chat messages. No validation. Status: closed, green.
- Architecture: CRUD functions for the six tables, using `get_connection` from `app.db.connection`.
- Interfaces: profile read/update (cash), positions list and upsert, trade insert, snapshot insert and history list.
- Depends on: fin-1lq, fin-u8a.
- Consumed by: fin-8x5, fin-t3i, fin-nfq.
- Acceptance: insert and read round-trip for each table; positions upsert updates quantity and average cost; no SQL appears in engine or routes.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection and lazy schema init from `finally/backend/app/db/schema.sql` and `finally/backend/app/db/seed.py`. Status: closed, green.
- Architecture: `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None`. No business rules here.
- Interfaces: `get_connection(path)`, `init_db(path)`.
- Depends on: fin-u8a.
- Consumed by: fin-f91; `finally/backend/app/main.py` lifespan hook (`init_db`).
- Acceptance: `init_db` creates the six tables and seeds user `default` with cash 10000.0 and ten watchlist tickers; running it twice does not duplicate seed rows; `get_connection` returns row access by column name.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-pkh: finally/backend/app/portfolio/__init__.py
- Scope: package marker for `app.portfolio`. No imports, no logic. Status: closed, green.
- Architecture: repository, engine and snapshot modules live beside it.
- Interfaces: none.
- Depends on: none.
- Consumed by: fin-f91, fin-8x5, fin-t3i.
- Acceptance: `import app.portfolio` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.portfolio"`

### fin-u8a: finally/backend/app/db/__init__.py
- Scope: package marker for `app.db`. No imports, no logic. Status: closed, green.
- Architecture: marks the `db` package.
- Interfaces: none.
- Depends on: none.
- Consumed by: fin-1lq, fin-f91.
- Acceptance: `import app.db` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.db"`

## Ordering

Open debt first: fin-9ak and fin-ufq. Their dependencies (fin-nfq, fin-wn4, fin-8x5, fin-t3i, fin-f91, fin-1lq, fin-pkh, fin-u8a) are already green and are listed after them as the dependency context the tests consume. The shared phase gate runs both test files together, so the two open beads must close before the phase can pass.

## Future considerations

Watchlist routes and chat schemas belong to later phases and are intentionally absent from this plan.
