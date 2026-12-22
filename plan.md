# Implementation plan: database-portfolio-engine

Active phase: Database & Portfolio Engine. Implement beads for this phase only. Bead IDs below come from `bd list --limit=0 ` in this session. The ten beads already exist and are closed because their validated files are on disk. Do not create duplicates. Reopen a bead only if its file is missing or stubbed.

## Bead map

### fin-u8a: finally/backend/app/db/__init__.py
- Scope: Package marker for `app.db`. Imports nothing and defines no logic. `__all__` is empty.
- Architecture: architecture.md, database layer. `connection.py` owns SQLite helpers, `schema.sql` owns DDL, `seed.py` owns default seed data.
- Interfaces: `__all__: list[str] = []`
- Depends on: <none>
- Consumed by: finally/backend/app/db/connection.py
- Acceptance: module imports cleanly as `app.db`; no eager imports of `connection`, `schema` or `seed`.
- Verify: `cd finally/backend && uv run python -c "import app.db"`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection and initialisation. Creates the database file and parent directory, applies the schema, and seeds default data on first run.
- Architecture: database-and-portfolio spec, storage section.
- Interfaces: `init_db()` creates tables and seeds if empty. `get_connection()` returns a configured sqlite3 connection with row factory and foreign keys enabled.
- Depends on: finally/backend/app/db/__init__.py
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/api/routes_portfolio.py
- Acceptance: `init_db()` is idempotent; a second call does not duplicate seed rows; the default cash balance is 10000.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-pkh: finally/backend/app/portfolio/__init__.py
- Scope: Package marker for `app.portfolio`. Imports nothing and defines no logic.
- Architecture: portfolio layering. SQL CRUD lives in `repository.py`, trade math in `engine.py`, snapshots in `snapshots.py`.
- Interfaces: `__all__: list[str] = []`
- Depends on: <none>
- Consumed by: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py
- Acceptance: `import app.portfolio` succeeds with no side effects.
- Verify: `cd finally/backend && uv run python -c "import app.portfolio"`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: SQL CRUD for cash balance, positions, trades, watchlist and portfolio snapshots. No trade validation here.
- Architecture: database-and-portfolio spec, schema and repository section.
- Interfaces: `get_cash_balance()`, `list_positions()`, `insert_snapshot(total_value)`, plus trade insert and position upsert helpers.
- Depends on: finally/backend/app/db/connection.py, finally/backend/app/portfolio/__init__.py
- Consumed by: finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/api/routes_portfolio.py
- Acceptance: a position's quantity and average cost persist across reads; snapshots are ordered by time; reads never mutate state.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: Trade validation and execution. Buys need sufficient cash. Sells need sufficient shares. Quantities must be positive. Prices come from the shared price cache.
- Architecture: database-and-portfolio spec, trade rules section.
- Interfaces: `execute_trade(repo, cache, ticker, side, quantity)` returns the updated portfolio state or raises a validation error.
- Depends on: finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/__init__.py
- Consumed by: finally/backend/app/api/routes_portfolio.py, finally/backend/app/portfolio/snapshots.py
- Acceptance: buy with insufficient cash is rejected and leaves state unchanged; sell of more shares than held is rejected; a full sell removes the position; a partial sell reduces quantity and keeps average cost.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: Portfolio valuation and snapshot recording. Total value = cash + sum(quantity * current price). Positions without a cached price contribute nothing.
- Architecture: database-and-portfolio spec, snapshot section.
- Interfaces: `compute_total_value(repo, cache) -> float`, `record_snapshot(repo, cache) -> float`.
- Depends on: finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/routes_portfolio.py
- Acceptance: a snapshot is persisted with the computed total; a position missing from the cache is skipped; the value matches cash plus marked positions.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-wn4: finally/backend/app/api/schemas.py
- Scope: Pydantic request and response models for portfolio, trade, watchlist and snapshot endpoints. Field names match api-contracts.md.
- Architecture: api-contracts spec.
- Interfaces: request models for trade and watchlist, response models for portfolio, position and snapshot.
- Depends on: finally/backend/app/portfolio/__init__.py
- Consumed by: finally/backend/app/api/routes_portfolio.py
- Acceptance: trade request rejects a missing ticker or a non-positive quantity; response field names match the contract.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-nfq: finally/backend/app/api/routes_portfolio.py
- Scope: HTTP routes for portfolio, trades, watchlist and history. Routes delegate to the repository, engine and snapshot modules.
- Architecture: api-contracts spec, portfolio routes section.
- Interfaces: GET portfolio, POST trade, GET portfolio history, and watchlist routes, using the exact paths from api-contracts.md.
- Depends on: finally/backend/app/api/schemas.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/portfolio/repository.py
- Consumed by: finally/backend/app/main.py
- Acceptance: a successful trade returns 200 with the updated portfolio; an invalid trade returns 400 and changes nothing; GET portfolio returns positions and total value.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-chp: finally/backend/tests/test_portfolio.py
- Scope: Unit tests for the repository, engine and snapshot modules, using a temporary SQLite database.
- Architecture: testing-and-e2e spec, backend unit tests.
- Interfaces: pytest fixtures for a temp database and a stub price cache.
- Depends on: finally/backend/app/db/connection.py, finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py
- Consumed by: <none>
- Acceptance: each trade rule has a passing test; snapshot total equals cash plus marked positions; `init_db` idempotency is covered.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-lv4: finally/backend/tests/test_portfolio_api.py
- Scope: API tests for portfolio, trade and history endpoints using the FastAPI test client.
- Architecture: testing-and-e2e spec, backend API tests.
- Interfaces: test client fixture bound to the app.
- Depends on: finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/schemas.py
- Consumed by: <none>
- Acceptance: a buy then GET portfolio shows the position; an invalid trade returns 400; history returns snapshots in time order.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

## Queue order

Dependencies run first: fin-u8a, fin-pkh, fin-1lq, fin-f91, fin-8x5, fin-t3i, fin-wn4, fin-nfq, fin-chp, fin-lv4. The shared gate is `cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q`.

## Future considerations

- Watchlist-driven price streaming belongs to the market-data phase.
- LLM trade execution belongs to the assistant phase.
