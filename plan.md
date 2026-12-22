# Implementation plan

Active delivery phase: `database-portfolio-engine`. Bead IDs below come from `bd list --status=open --flat --limit=0 in this session. Work the open beads first. Closed beads for this phase (for example `fin-ejb` for `finally/backend/app/db/__init__.py`) are verified, not reworked, unless the phase gate fails.

## Phase verification gate

The active phase is complete only when this command succeeds from the rig root (`fin/mayor/rig`):

`grep -q "init_db" finally/backend/app/main.py && grep -q "record_snapshot" finally/backend/app/main.py && test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)`

Every bead below is a precondition for this gate. Do not weaken the gate to pass a single bead. Wire `init_db` and `record_snapshot` into `finally/backend/app/main.py` through the lifespan hook, as described under Phase wiring.

## Bead map

### fin-ejb: finally/backend/app/db/__init__.py
- Scope: package marker for `finally/backend/app/db/`. Exports nothing business-level.
- Architecture: `finally/backend/app/db/__init__.py` in the Database & Portfolio Engine phase.
- Interfaces: none (package marker).
- Depends on: `<none>`.
- Consumed by: fin-1lq (`finally/backend/app/db/connection.py`), fin-f91 (repository).
- Acceptance:
  - File exists and imports cleanly with `cd finally/backend && uv run python -c "import app.db"`.
  - Contains no SQL and no business rules.
- Verify: `cd finally/backend && uv run python -c "import app.db"`

### fin-1lq: finally/backend/app/db/connection.py
- Scope: SQLite connection helpers. Exports `def get_connection(path) -> sqlite3.Connection` and `def init_db(path) -> None`.
- Architecture: `init_db` lazily creates the schema from `finally/backend/app/db/schema.sql` and seeds `users_profile` (id `default`, cash `10000.0`) and ten watchlist tickers when tables are missing.
- Interfaces: `get_connection(path) -> sqlite3.Connection`; `init_db(path) -> None`.
- Depends on: fin-ejb (`finally/backend/app/db/__init__.py`), `finally/backend/app/db/schema.sql` and `finally/backend/app/db/seed.py` from project-foundation-support.
- Consumed by: fin-f91 (repository), fin-126 (routes via app state), `finally/backend/app/main.py` lifespan (`init_db` call).
- Acceptance:
  - `init_db` on an empty path creates all six tables and the default seed.
  - Calling `init_db` twice does not duplicate seed rows.
  - No business rules (no trade validation) in this file.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q -k init_db`

### fin-7pa: finally/backend/app/portfolio/__init__.py
- Scope: package marker for `finally/backend/app/portfolio/`.
- Architecture: exports nothing beyond package marker.
- Interfaces: none.
- Depends on: `<none>`.
- Consumed by: fin-f91, fin-8x5, fin-t3i.
- Acceptance:
  - `import app.portfolio` succeeds from `finally/backend`.
- Verify: `cd finally/backend && uv run python -c "import app.portfolio"`

### fin-7ip: finally/backend/app/api/schemas.py
- Scope: Pydantic models `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`, plus watchlist and chat models named in architecture.
- Architecture: `TradeRequest` is `{ticker, quantity, side}`; `PortfolioResponse` carries positions, cash balance, total value and unrealized P&L; `HistoryResponse` carries snapshot points for the P&L chart.
- Interfaces: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse` (exact field names from architecture.md).
- Depends on: fin-ejb.
- Consumed by: fin-126 (`finally/backend/app/api/routes_portfolio.py`), fin-lv4 tests.
- Acceptance:
  - `TradeRequest` rejects a non-positive quantity at validation time or leaves it to the engine with a 4xx result, consistently with SPEC.
  - `side` accepts only `buy` or `sell`.
  - Models import without starting the app.
- Verify: `cd finally/backend && uv run python -c "from app.api.schemas import TradeRequest, TradeResponse, PortfolioResponse, HistoryResponse"`

### fin-126: finally/backend/app/api/routes_portfolio.py
- Scope: routes `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` (canonical SPEC paths).
- Architecture: handlers call `execute_trade(repo, cache, ticker, quantity, side)` and `record_snapshot`; read cache from `request.app.state`.
- Interfaces: `router` (APIRouter) exporting the three routes above.
- Depends on: fin-7ip (schemas), fin-1lq (`get_connection`), fin-f91 (repository), fin-8x5 (engine), fin-t3i (snapshots).
- Consumed by: `finally/backend/app/api/__init__.py` router registration.
- Acceptance:
  - `GET /api/portfolio` returns cash balance, positions with unrealized P&L, and total value.
  - `POST /api/portfolio/trade` returns 4xx for insufficient cash, overselling, or unknown ticker, and the portfolio is unchanged.
  - `GET /api/portfolio/history` returns snapshots ordered by time.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-lv4: finally/backend/tests/test_portfolio_api.py
- Scope: HTTP tests for the three routes above.
- Architecture: status codes, response shapes, and rejection paths per SPEC section 4.
- Interfaces: none (test module).
- Depends on: fin-126, fin-7ip.
- Consumed by: phase gate.
- Acceptance:
  - A buy that exceeds cash returns 4xx and cash is unchanged.
  - A sell larger than the held quantity returns 4xx and the position is unchanged.
  - A valid buy then GET `/api/portfolio` shows the new position and reduced cash.
  - No `assert True` placeholders.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio_api.py -q`

### fin-f91: finally/backend/app/portfolio/repository.py
- Scope: CRUD for profile, positions, trades, snapshots, watchlist and chat messages. No validation.
- Architecture: uses `get_connection` from `finally/backend/app/db/connection.py`.
- Interfaces: CRUD functions per table (no business validation).
- Depends on: fin-1lq, fin-ejb, fin-7pa.
- Consumed by: fin-8x5 (engine), fin-t3i (snapshots), fin-126 (routes).
- Acceptance:
  - Position rows are unique per `(user_id, ticker)`.
  - Trade rows are append-only.
  - Snapshot rows carry `total_value` and `recorded_at`.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q -k repository`

### fin-8x5: finally/backend/app/portfolio/engine.py
- Scope: `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`. Market orders at the cache price, zero fees, weighted average cost on buy, no short selling.
- Architecture: writes a post-trade snapshot via `record_snapshot`.
- Interfaces: `execute_trade(repo, cache, ticker, quantity, side) -> TradeResult`.
- Depends on: fin-f91, fin-t3i.
- Consumed by: fin-126, `finally/backend/tests/test_portfolio.py`.
- Acceptance:
  - Buy with insufficient cash raises a rejection and leaves cash and positions unchanged.
  - Sell with quantity above the held amount is rejected with no state change.
  - Weighted average cost updates correctly across two buys at different prices.
  - Selling the full position deletes the position row.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

### fin-t3i: finally/backend/app/portfolio/snapshots.py
- Scope: `def record_snapshot(repo, cache) -> float` computes `cash_balance + sum(quantity * price)` and persists it.
- Architecture: called every 30 seconds by the lifespan background task and after each trade.
- Interfaces: `record_snapshot(repo, cache) -> float`.
- Depends on: fin-f91, fin-1lq.
- Consumed by: fin-8x5, fin-126, `finally/backend/app/main.py` lifespan.
- Acceptance:
  - Total value equals cash plus marked-to-market positions.
  - A snapshot row is written on each call.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q -k snapshot`

### fin-chp: finally/backend/tests/test_portfolio.py
- Scope: unit tests for buy and sell math, P&L, rejection of insufficient cash and overselling, and snapshot recording.
- Architecture: maps to SPEC section 4 and the database-portfolio-engine requirements.
- Interfaces: none (test module).
- Depends on: fin-8x5, fin-t3i, fin-f91, fin-1lq.
- Consumed by: phase gate.
- Acceptance:
  - Tests reference the SPEC rules they prove (zero fees, weighted average cost, no short selling).
  - Each rejection path is asserted, not only the happy path.
  - No trivial always-pass tests.
- Verify: `cd finally/backend && uv run pytest tests/test_portfolio.py -q`

## Phase wiring (not a bead)

`finally/backend/app/main.py` is not in `required_files`, but the phase gate greps it for `init_db` and `record_snapshot`. Wire both through lazy imports inside the lifespan hook (architecture HTTP and entrypoint items 2 and 4) so no import-time dependency on `app.db` or `app.portfolio` is added to `main.py`. This wiring is a shared responsibility of fin-1lq, fin-t3i and fin-126; it does not require new beads.

## Future considerations

- Chat-driven trades reuse `execute_trade` in the ai-trading-assistant phase; do not add chat behavior here.
