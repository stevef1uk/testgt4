# Test Plan — FinAlly (fin)

## Requirements → tests

### project-foundation

Requirement: `GET /api/health` on the app built by `create_app(...)` returns 200 with JSON body exactly `{"status": "ok"}` (SPEC canonical routes; architecture "Requirements / project-foundation").
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `create_app()` returns a `fastapi.FastAPI` instance and registers `/api/health`.
- `GET /api/health` through `TestClient` responds 200 with decoded JSON equal to `{"status": "ok"}` (no extra keys).
- Health route is registered from the `APIRouter` in `finally/backend/app/api/__init__.py`, not declared inline in `main.py`.
Assertions:
- `isinstance(create_app(), FastAPI)` and `/api/health` present in the app route paths.
- `response.status_code == 200` and `response.json() == {"status": "ok"}`.
- No test is always-pass (no `assert True`, no import-only checks).


### project-foundation
Requirement: `GET /` serves the static export `index.html` from `FRONTEND_OUT_DIR` (default `parents[2]/frontend/out`) when present and returns 503 with a diagnostic body when the export is missing — never a placeholder page.
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `FRONTEND_OUT_DIR` points at a temporary directory with no `index.html`: `GET /` returns 503.
- `FRONTEND_OUT_DIR` points at a temporary directory containing a fixture `index.html`: `GET /` returns 200 with that file's content.
- Both cases set `FRONTEND_OUT_DIR` to a pytest `tmp_path` directory, so the test never depends on whether `finally/frontend/out/` has been produced by `npm run build` yet in the phase gate (the gate runs `pytest tests/test_health.py -q` before `npm run build`).
- Response never contains placeholder/"coming soon" text.
Assertions:
- `response.status_code == 503` when `index.html` is absent, and body is a non-empty diagnostic string.
- `response.status_code == 200` and body contains the fixture file's content when present.
- Neither response body contains placeholder/"coming soon" text.


### project-foundation
Requirement: `finally/frontend/next.config.js` sets `output: 'export'`, and the phase-1 dashboard page `finally/frontend/app/page.tsx` renders the real shell — a `FinAlly` heading, the `$10,000` seeded cash figure, and the connection status indicator — with no placeholder text (plan.md fin-vk6 / fin-ev2 acceptance; SPEC.md item 1 "Real Dashboard on First Load"; docs/specs/delivery-phases.md Phase 1 exit criteria).
Level: unit
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `finally/frontend/next.config.js` source declares `output: 'export'`.
- `finally/frontend/app/page.tsx` source renders the `FinAlly` heading, the `$10,000` cash figure, and a connection status indicator marker.
- `finally/frontend/app/layout.tsx` sets a metadata title containing `FinAlly`.
- Neither page source contains placeholder / "coming soon" / "lorem ipsum" stub text.
- These assertions read the committed phase-1 source files, not the build output `finally/frontend/out/`, so the suite stays independent of the gate's `pytest` → `npm run build` order. The built artifact (`finally/frontend/out/index.html`) is verified after the build by the `test -f finally/frontend/out/index.html` bead checks and, end-to-end as served HTML, by the `testing-release` Playwright dashboard spec.
Assertions:
- `next.config.js` text matches an `output` assignment of `'export'` or `"export"`.
- Decoded `page.tsx` text contains `FinAlly`, `10,000`, and a connection-status marker, and contains no placeholder/"coming soon"/"lorem ipsum" text.
- `layout.tsx` text contains a metadata `title` containing `FinAlly`.
- Every check is a real content assertion (no `assert True`, no import-only or file-exists-only checks).


### project-foundation
Requirement: The app is single-user with no authentication and no CORS layer — canonical routes and `GET /` must succeed without credentials and responses must not emit CORS allow-origin headers (architecture.md Constraints: "market orders only; no auth; no CORS (same-origin)"; docs/specs/frontend-ui.md §3).
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `GET /api/health` succeeds with no `Authorization` header and no cookie (no 401/403 branch).
- `GET /` succeeds (200 with export, or 503 diagnostic when missing) with no credentials — never 401/403.
- `create_app()` registers no `CORSMiddleware`, and responses from `/api/health`, `/` and a canonical `/api/*` probe carry no `Access-Control-Allow-Origin` header, even when the request sends an `Origin` header.
Assertions:
- Status codes for `/api/health` (200) and `/` (200 or 503, never 401/403) without any auth headers.
- `"access-control-allow-origin" not in {k.lower() for k in response.headers}` for `/api/health`, `/` and the probe route.
- `create_app().user_middleware` contains no CORS middleware entry.

### project-foundation

Requirement: `finally/backend/app/main.py` exposes `def create_app(...) -> FastAPI` and a module-level `app = create_app()` so `uvicorn app.main:app --host 0.0.0.0 --port 8010` is a valid launch command (architecture.md "Requirements / project-foundation" and entrypoint wiring; plan.md bead `fin-ykj` acceptance).
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `import app.main` yields a module attribute named `app` that is the result of `create_app()` (a `fastapi.FastAPI` instance), not `None` and not a bare factory function.
- `app` is usable as an ASGI app: `TestClient(app)` serves `GET /api/health` with `200` and `{"status": "ok"}`.
- The module-level `app` and a fresh `create_app()` both expose the same `/api/health` route (factory is idempotent, no route duplication).
Assertions:
- `hasattr(app.main, "app")` and `isinstance(app.main.app, fastapi.FastAPI)`.
- `TestClient(app.main.app).get("/api/health").status_code == 200` and `.json() == {"status": "ok"}`.
- `app.main.app is not app.main.create_app` (the export is an instance, not the factory callable), and `/api/health` appears exactly once in the route paths of both the module-level `app` and a fresh `create_app()`.

### project-foundation

Requirement: `import app.main` must succeed with only phase-1 modules present — DB init, market providers and background tasks are imported lazily inside `create_app` rather than at module import time (architecture.md "Requirements / project-foundation"; plan.md `main.py` scope and "Notes on phase boundaries"; bead `fin-ykj` acceptance: `uv run python -c "import app.main"`).
Level: unit
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- `import app.main` succeeds without importing `app.db`, `app.db.connection`, `app.market`, `app.market.stream`, `app.portfolio` or `app.llm` modules at import time (lazy imports inside the factory).
- Module-level import of `app.main` does not require `MASSIVE_API_KEY`, `OPENROUTER_API_KEY` or `LLM_MOCK` to be set in the environment.
- `create_app()` is still callable and returns a `FastAPI` instance after the lazy-import constraint holds.
Assertions:
- After importing `app.main`, none of `app.db`, `app.db.connection`, `app.market`, `app.market.stream`, `app.portfolio`, `app.llm` are present in `sys.modules` (checked in a fresh subprocess/interpreter or before any factory call).
- Importing `app.main` with those phase-2+ modules absent/blocked (e.g. `sys.modules[name] = None` guard or subprocess with only phase-1 packages installed) exits 0.
- `import app.main` with `MASSIVE_API_KEY`, `OPENROUTER_API_KEY` and `LLM_MOCK` unset succeeds, and `create_app()` returns a `fastapi.FastAPI` instance.

### project-foundation-support

Requirement: `finally/backend/app/db/schema.sql` defines the six SPEC tables (`users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`) with every SPEC column, default and constraint, and `finally/backend/app/db/seed.py` seeds user `default` with cash `10000.0` and the ten watchlist tickers; both files use only the Python standard library `sqlite3` and `seed.py` never imports `app.db.connection` (docs/specs/database-and-portfolio.md §2–§3; architecture.md "Requirements / project-foundation-support" phase note; plan.md beads fin-oip, fin-8ho, fin-eg2).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- Executing `schema.sql` directly through stdlib `sqlite3.connect(":memory:")` (no import of `app.db.connection`, which is delivered by a later phase) creates all six tables; re-executing the same `schema.sql` on the same connection is idempotent (no error, table set unchanged, `CREATE TABLE IF NOT EXISTS`).
- Required columns and defaults exist: `users_profile(id default "default", cash_balance default 10000.0, created_at)`, `watchlist(id, user_id default "default", ticker, added_at)`, `positions(id, user_id, ticker, quantity, avg_cost, updated_at)`, `trades(id, user_id, ticker, side, quantity, price, executed_at)`, `portfolio_snapshots(id, user_id, total_value, recorded_at)`, `chat_messages(id, user_id, role, content, actions, created_at)`.
- Native schema defaults are pinned: `users_profile.id` defaults to `'default'` and `users_profile.cash_balance` defaults to `10000.0`, so an insert omitting those columns yields `id == 'default'` and `cash_balance == 10000.0`.
- Constraints: `watchlist` and `positions` enforce `UNIQUE(user_id, ticker)`; a duplicate `(default, 'AAPL')` insert raises `sqlite3.IntegrityError`, while the same ticker for a different `user_id` is accepted (cross-user rows allowed).
- `seed.py` imports only the standard library (`sqlite3`, stdlib helpers) and does not import `app.db.connection` or any `app.db` module (verified by an AST/source import scan of `seed.py`); it operates on a caller-supplied `sqlite3.Connection`.
- `seed.py` inserts exactly one `users_profile` row `id="default"` with `cash_balance == 10000.0` and exactly ten `watchlist` rows for `user_id="default"`: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX — no extras.
- Re-running seed is idempotent: row counts and the `10000.0` balance are unchanged.
Assertions:
- Table-name set from `sqlite_master` equals the six SPEC table names.
- `PRAGMA table_info(<table>)` for each table contains every SPEC column listed above; `dflt_value` is `'default'` for `users_profile.id` and for every `user_id` column, and `10000.0` for `users_profile.cash_balance`; `trades.side` and `chat_messages.role`/`content`/`actions` columns are present.
- Executing `schema.sql` a second time on the same `:memory:` connection raises nothing and the table-name set is unchanged (explicit idempotent re-execution assertion).
- Inserting a `users_profile` row with `id` and `cash_balance` omitted and reading it back yields `id == 'default'` and `cash_balance == 10000.0`.
- `sqlite3.IntegrityError` raised on a second `(default, 'AAPL')` watchlist insert and on a duplicate `(default, 'AAPL')` positions insert; inserting `(other_user, 'AAPL')` into both tables succeeds.
- Source/AST scan of `finally/backend/app/db/seed.py` finds `import sqlite3` and no import of `app.db.connection` (or any `connection` module under `app.db`); `test_schema.py` likewise imports `sqlite3` directly, not `app.db.connection`.
- Seed result: one profile with `cash_balance == 10000.0` and the exact ten-ticker set for user `default`.
- Second seed call leaves profile count 1, watchlist count 10 and cash `10000.0`.


### project-foundation-support

Requirement: `finally/Dockerfile` is the two-stage image from docs/TECH_STACK.md §5 — Stage 1 `node:20-slim` builds the frontend static export, Stage 2 `python:3.12-slim` installs `uv` deps from `uv.lock`, sets `WORKDIR /app/backend`, copies the Stage 1 export to `/app/frontend/out`, `EXPOSE 8010`, and launches `uvicorn app.main:app --host 0.0.0.0 --port 8010` (plan.md bead fin-916).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- Stage 1 is exactly `FROM node:20-slim AS frontend-builder`, `WORKDIR /build/finally/frontend`, `COPY finally/frontend/ ./`, then `RUN npm install --ignore-scripts && npm run build`; the frontend source tree is copied as a directory (no later-phase component path named as a COPY input).
- Stage 2 starts from `FROM python:3.12-slim`, runs `pip install --no-cache-dir uv`, `WORKDIR /app/backend`, copies `finally/backend/pyproject.toml finally/backend/uv.lock ./` and `COPY finally/backend/app ./app`, runs `uv sync --no-dev`, and copies the export with `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out`.
- Image tail sets `ENV PATH="/app/backend/.venv/bin:${PATH}"`, `EXPOSE 8010`, and `ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]` verbatim — no separate `CMD`, and no `RUN mkdir -p /app/db` line.
- Build inputs are paths that exist in this phase (`finally/frontend/` tree, `finally/backend/pyproject.toml` + `finally/backend/uv.lock` + `finally/backend/app/`), and there is no placeholder/sleep stub command.
Assertions:
- Dockerfile text contains `FROM node:20-slim AS frontend-builder`, `WORKDIR /build/finally/frontend`, `COPY finally/frontend/ ./`, `RUN npm install --ignore-scripts && npm run build`, `FROM python:3.12-slim`, `WORKDIR /app/backend`, `uv sync --no-dev`, `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out`, `ENV PATH="/app/backend/.venv/bin:${PATH}"`, `EXPOSE 8010`, and `ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]`.
- The pinned ordered sequence holds: index of `FROM node:20-slim AS frontend-builder` < `WORKDIR /build/finally/frontend` < `COPY finally/frontend/ ./` < `RUN npm install --ignore-scripts && npm run build` < `FROM python:3.12-slim` < `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out` < `ENV PATH` < `EXPOSE 8010` < `ENTRYPOINT [...]`.
- Dockerfile has no line starting `CMD` and no substring `mkdir -p /app/db`; there is no sleep/tail stub entrypoint.
- Dockerfile declares two stages (exactly two `FROM` instructions) and the `COPY finally/frontend/ ./` input enumerates no later-phase component path.


### project-foundation-support

Requirement: `finally/docker-compose.yml` reproduces the SPEC run command: service built from `finally/Dockerfile` with build context `.`, port `8010:8010`, volume `finally-data:/app/db`, env file `.env`, and a declared named volume `finally-data` (docs/TECH_STACK.md §5; plan.md bead fin-u17).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- Compose file defines exactly one app service built from `dockerfile: finally/Dockerfile` with build context `.`, port mapping `8010:8010`, volume mount `finally-data:/app/db`, and `env_file: .env`.
- The named volume `finally-data` is declared at top level; there is no `playwright`/`test` service and no `command:` override of the image `ENTRYPOINT` (the file is the SPEC app wrapper, not the Playwright harness).
Assertions:
- Compose text has build `context: .` and `dockerfile: finally/Dockerfile`, port `8010:8010`, volume `finally-data:/app/db`, `env_file` referencing `.env`, and a top-level `volumes` declaring `finally-data`.
- No service is named/typed `playwright` or `test`, no `command:` key overrides the container entrypoint, and the text contains no `npx playwright test` / `playwright-go-test` harness command.


### project-foundation-support

Requirement: `finally/.env.example` defines the three SPEC environment variables (`OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY`) with empty/placeholder values only — no live credentials and no non-SPEC keys — so `cp .env.example .env` yields a valid runtime config (docs/TECH_STACK.md §4; plan.md bead fin-5k2).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- `.env.example` contains `KEY=value` lines for `OPENROUTER_API_KEY`, `LLM_MOCK`, and `MASSIVE_API_KEY`.
- API key values are empty or a placeholder token; `LLM_MOCK` is a boolean value; no real key pattern or extra key is present.
Assertions:
- Parsed key set of the file contains `OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY` and no non-SPEC keys.
- `OPENROUTER_API_KEY`/`MASSIVE_API_KEY` values match empty-or-placeholder (no live secret pattern); `LLM_MOCK` value is `false` or `true`.


### project-foundation-support

Requirement: `finally/scripts/start_mac.sh` is an idempotent bash wrapper: preserves caller-exported env vars (no `.env` placeholder override), builds `frontend/out/index.html` when missing, runs `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally` forwarding overridden vars via `-e`, and prints `http://localhost:8010` (docs/TECH_STACK.md §4–§5; plan.md bead fin-1uy).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- `start_mac.sh` passes `bash -n` and contains the exact SPEC run command `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally` as its launch path.
- Build-on-missing behaviour: builds the `finally` image when needed (guarded `docker build` / image-presence check using `finally/Dockerfile`) and builds the frontend static export `(cd frontend && npm run build)` when `frontend/out/index.html` is missing.
- Preserves caller-exported env vars (`OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY`) so `.env`/`--env-file` placeholders never override non-empty exported values, and forwards those overrides to `docker run` via `-e`.
- Prints `http://localhost:8010` and is idempotent on repeat runs.
Assertions:
- Script compiles under `bash -n` (subprocess exit 0) and is executable.
- Script text contains `finally-data:/app/db`, `-p 8010:8010`, `--env-file .env`, image `finally`, and `http://localhost:8010`.
- Script text contains a `frontend/out/index.html` existence check plus `npm run build` fallback, a `docker build`/image-presence guard, caller env preservation (save/restore of non-empty exported vars), and `-e` forwarding of overridden vars to `docker run`.


### project-foundation-support

Requirement: `finally/scripts/stop_mac.sh` is an idempotent bash wrapper that stops and removes the running container without deleting the `finally-data` volume, and exits cleanly when no container is running (docs/TECH_STACK.md §5; plan.md bead fin-0fd).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- `stop_mac.sh` stops and removes the running `finally` container, never deletes the `finally-data` volume, and exits cleanly on repeat runs when no container is running (guarded/no-op branch).
Assertions:
- Script compiles under `bash -n` (subprocess exit 0) and is executable.
- Script text contains container stop/removal commands (e.g. `docker stop`/`docker rm -f` on the `finally` container) and never contains `docker volume rm` or otherwise removes `finally-data`.
- Re-running the stop path with an already-absent container exits 0 (idempotent), and the volume-preservation rule is asserted (no `volume rm`/volume prune of `finally-data` in the text).


### project-foundation-support

Requirement: `finally/frontend/next-env.d.ts` carries the standard Next.js ambient references (no hand-written app logic), and the frontend project type-checks and builds under the phase gate `npm install --ignore-scripts && npm run build` producing `finally/frontend/out/index.html` (docs/TECH_STACK.md §3; plan.md bead fin-xsz).
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- `next-env.d.ts` contains the standard Next.js reference lines and no custom type/app code.
- The frontend project declares static export (`next.config.js` `output: 'export'`) and `tsconfig.json` includes the app sources so the gate build compiles the type reference file.
Assertions:
- `next-env.d.ts` text contains `/// <reference types="next" />` and `next/image-types/global`, with no app logic declarations.
- `next.config.js` declares `output` `'export'`; the phase gate `npm run build` exits 0 and produces `finally/frontend/out/index.html` (asserted by the gate, not by requiring build order inside the pytest process).

### core-market-infrastructure

Requirement: `finally/backend/app/market/base.py` exports `MarketDataProvider`, an abstract base declaring `start`, `stop`, `add_ticker` and `remove_ticker`; `SimulatorProvider` and `MassiveProvider` both subclass it and the base cannot be instantiated directly (architecture ownership table; docs/specs/market-data.md §1).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- `MarketDataProvider` is importable from `app.market.base` and is an ABC declaring `start`, `stop`, `add_ticker`, `remove_ticker`.
- Instantiating `MarketDataProvider()` directly raises `TypeError` (abstract methods unimplemented).
- `SimulatorProvider` and `MassiveProvider` are both subclasses/instances of `MarketDataProvider`.
- `finally/backend/app/market/__init__.py` re-exports the package surface (`MarketDataProvider`, `PriceCache`, `SimulatorProvider`, `MassiveProvider`, `price_event_stream` / poller entry points) so downstream phases import from `app.market`, and the package imports cleanly without DB or network side effects.
Assertions:
- `issubclass(SimulatorProvider, MarketDataProvider)` and `issubclass(MassiveProvider, MarketDataProvider)`.
- `pytest.raises(TypeError)` when calling `MarketDataProvider()`.
- `set(d['name'] for d in ...)` over the base class declares exactly `{'start','stop','add_ticker','remove_ticker'}` as abstract methods.
- `import app.market` exposes the expected public names (each is a class/callable or async function, not `None`), and importing the package performs no file I/O or HTTP calls.

### core-market-infrastructure

Requirement: `SimulatorProvider` generates prices with Geometric Brownian Motion from realistic seed prices for the ten watchlist tickers (AAPL ~$190, GOOGL ~$175, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX), updates at ~500ms intervals as an in-process background task, produces correlated moves across tickers, and emits occasional random 2–5% event jumps (docs/specs/market-data.md §2).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- Seed prices exist for all ten tickers and are in the realistic range (AAPL ≈ 190, GOOGL ≈ 175; all > 0, not equal/placeholder constants).
- A GBM tick keeps prices positive and changes them; per-ticker drift/volatility parameters are configurable and reproducibility is deterministic with a fixed seed/RNG.
- Tick interval is ~500ms (configurable interval constant/method equals 500ms by default and a short-interval test run completes in bounded time rather than 0.5s per manual step).
- Correlated moves: driving a tech-ticker price change moves other tech tickers in the same direction more often than not (a shared market/tech factor), verified over multiple simulated ticks.
- Random events: over a bounded number of ticks (or with an injected RNG stub that forces an event) a ticker receives a sudden 2–5% move, and the event is exposed on the updated quote.
- `add_ticker`/`remove_ticker` mutate the tracked ticker set; `start` launches the background task and `stop` cancels it cleanly.
Assertions:
- Every generated price `> 0`; at least one ticker's price differs between two consecutive ticks.
- With a fixed RNG seed, two simulator instances produce identical tick sequences (determinism); with event injection, an event quote's absolute percent move is within `[2%, 5%]`.
- `direction` on every quote is one of `{"up","down","flat"}` and matches the sign of `price - previous_price` (flat only when equal).
- After `add_ticker('XYZ')` the ticker appears in `all()` output; after `remove_ticker` it no longer does; after `stop` the background task no longer writes to the cache.

### core-market-infrastructure

Requirement: `MassiveProvider` polls the Massive REST API (not WebSocket) for the union of all watched tickers on a configurable interval — 15s for free tier, 2–15s for paid tiers — and parses REST responses into the same quote format as the simulator (price, previous_price, change, change_percent, direction, timestamp) (docs/specs/market-data.md §3).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- The poll interval is configurable and defaults to 15 seconds when the tier/key is free (interval constant/property value, not a hardcoded per-tick sleep loop).
- The request universe is the union of tickers added via `add_ticker` across all callers: adding AAPL and MSFT then removing AAPL requests only MSFT; no duplicates in the requested ticker list.
- A valid REST fixture response (stubbed HTTP transport / monkeypatched fetch) parses into quotes carrying `price`, `previous_price`, `change`, `change_percent`, `direction`, `timestamp` in the shared quote shape.
- Malformed REST responses — HTTP 500/429, non-JSON body, empty body, JSON missing the price field, or non-numeric price — do not raise out of the poll loop: the provider logs/skips, leaves the cached value unchanged, and continues polling.
- `start` launches the polling task and `stop` cancels it cleanly.
Assertions:
- Default poll interval equals 15s (and an injected configurable interval is honoured in the request schedule).
- Captured outbound request ticker set equals the union of watched tickers, is duplicate-free, and reflects `add_ticker`/`remove_ticker` changes.
- Parsed quote keys equal the shared quote key set and `direction` is consistent with `change`.
- For each malformed fixture, the poll call returns without exception, the cache value is unchanged, and a subsequent valid fixture still updates the cache.
- Stub HTTP/transport is used for all Massive tests — no real network call occurs.

### core-market-infrastructure

Requirement: `finally/backend/app/market/cache.py` exports `PriceCache` (`update`, `get`, `all`) holding, per ticker, latest price, previous price, change, change percent, direction (`up`/`down`/`flat`) and timestamp, written by the background task and read by SSE/portfolio/LLM (docs/specs/market-data.md §4; architecture ownership table).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- `update(ticker, price)` on an empty cache stores `previous_price == price` (or None) with `change == 0`, `direction == 'flat'`, and a timestamp.
- A subsequent `update(ticker, new_price)` sets `previous_price` to the prior price, computes `change = new - previous`, `change_percent = change / previous * 100`, and `direction` `up`/`down`/`flat` matching the sign.
- `get(ticker)` returns the full quote object for a present ticker and `None` (not a placeholder dict or invented zero quote) for an unknown/missing ticker.
- `all()` returns a mapping/listing of every tracked ticker's latest quote with all seven fields present.
- Cache stores are isolated per ticker and overwrite (not append) prior quotes.
Assertions:
- Returned quote exposes `ticker`, `price`, `previous_price`, `change`, `change_percent`, `direction`, `timestamp` keys with correct numeric types.
- `cache.get('UNKNOWN') is None`.
- Computed `change`, `change_percent` and `direction` match the arithmetic for an up-move, a down-move, and a same-price update (`flat`).
- `set(cache.all().keys())` equals the tickers fed to `update`, and each row carries all required fields.

### core-market-infrastructure

Requirement: `finally/backend/app/market/stream.py` exports `price_event_stream(cache) -> AsyncIterator[str]`, the SSE source for `GET /api/stream/prices`, emitting at ~500ms–1s cadence a complete named frame (`event: price\ndata: {...}\n\n`) AND a standard unnamed `data: {...}\n\n` frame, each JSON payload carrying `ticker`, `price`, `previous_price`, `change`, `change_percent`, `timestamp`, `direction` (docs/specs/market-data.md §5; architecture ownership table).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- Feed a populated `PriceCache`; consume the first frames from `price_event_stream(cache)` and confirm a complete named frame: `event: price` line followed by a `data: {json}` line, terminated by the blank-line SSE separator.
- The same emission also yields an unnamed frame (`data: {json}` with no `event:` line) for `source.onmessage` compatibility (W3C dispatch compatibility rule).
- Payload JSON of both frames decodes to the full quote object (all seven keys) for tracked tickers.
- Emitted frame cadence is within ~500ms–1s (configurable interval, default in that range); the generator yields continuously while the cache is updated and terminates when cancelled/finished.
- SSE frame serialization is newline-safe: JSON payload is a single line, frame ends with `\n\n`, and no frame is partially written.
Assertions:
- Named-frame regex matches `^event: price\ndata: (.+)\n\n` and its `json.loads` group has keys `{ticker, price, previous_price, change, change_percent, timestamp, direction}`.
- One of the yielded frames has no `event:` prefix and its `data:` JSON parses to the same key set.
- `direction` ∈ `{'up','down','flat'}` and matches sign of `change`.
- Default emission interval constant is in `[0.5, 1.0]` seconds (inclusive).

### core-market-infrastructure

Requirement: `finally/backend/app/market/poller.py` exports `async def run_market_task(provider, cache)` plus the 30-second snapshot loop helper; the market task starts the provider, pumps its quotes into the shared `PriceCache`, and both loops support clean lifecycle management — startup, cooperative cancellation and shutdown without leaking tasks (architecture ownership table; SPEC.md item 2/3; docs/specs/market-data.md §2).
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- `run_market_task(fake_provider, cache)` awaits the provider's start, subscribes to its quotes (or its pushed callback), and writes them into the shared cache so `cache.get(ticker)` reflects provider updates.
- `run_market_task` is a coroutine that runs until cancelled; cancelling the task raises `asyncio.CancelledError` at the task boundary, calls provider `stop()`/cleanup, and leaves no pending asyncio tasks behind.
- A provider failure (exception from provider start/poll) is surfaced or logged without hanging the event loop, and the cache stays consistent.
- The 30-second snapshot loop helper sleeps a configurable 30s interval by default, calls the snapshot callback once per interval, and is cancellable; it is idle/no-op when the snapshot callback is unset (snapshot wiring lands with the repository phase rather than failing in this phase).
Assertions:
- After `run_market_task` processes a provider tick, `cache.get(ticker)['price']` equals the provider's published price.
- Task cancellation completes within a short bound (`await asyncio.wait_for`), `provider.stop()` was called (flag set on the fake provider), and there are no leftover tasks in `asyncio.all_tasks()` beyond the current task.
- Snapshot-loop default interval equals 30 seconds and with an injected short interval the callback is invoked at least twice over a bounded run, then stops after cancellation.
- A provider raising during startup/poll does not leave a stuck task or corrupt cache entries.

### database-portfolio-engine

Requirement: Market-order trade engine with zero fees, weighted average cost, and no short selling; invalid trades return 4xx and leave state unchanged; snapshots recorded after each trade.
Level: unit
Test file: finally/backend/tests/test_portfolio.py
Bead ID: n/a
Phase: database-portfolio-engine
Scenarios:
- Buy 10 AAPL at $100: cash decreases by 1000, position quantity 10, `avg_cost == 100`.
- Second buy at a different price updates weighted `avg_cost` correctly.
- Sell reduces quantity and increases cash; selling the full position removes the row.
- Buy exceeding cash is rejected with 4xx and leaves cash/positions unchanged.
- Sell exceeding owned quantity is rejected with 4xx and leaves position unchanged (no short selling).
- Non-positive quantity and unknown/unpriced ticker are rejected.
- Selling at a loss yields the expected realized P&L effect on cash/total value.
Assertions:
- Repo state (cash, position rows, trades rows) matches the computed expected values.
- `record_snapshot` writes a `portfolio_snapshots` row with `total_value == cash + sum(qty * price)`.
- Rejected trades raise/return a 4xx error and perform no DB mutation.


### database-portfolio-engine
Requirement: Routes `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` wired through `routes_portfolio.py` and the Pydantic models in `schemas.py`.
Level: integration
Test file: finally/backend/tests/test_portfolio_api.py
Bead ID: n/a
Phase: database-portfolio-engine
Scenarios:
- `GET /api/portfolio` returns cash balance, total value, unrealized P&L, and positions list with ticker/quantity/avg_cost/current_price/unrealized_pnl.
- `POST /api/portfolio/trade` with `{ticker, quantity, side}` executes and returns the fill; subsequent `GET /api/portfolio` reflects it.
- Invalid side or non-positive quantity returns 422/4xx; insufficient cash and overselling return 4xx without mutating state.
- `GET /api/portfolio/history` returns timestamped `total_value` snapshots (at least one per trade).
Assertions:
- Response status codes and decoded JSON field names/types match `schemas.py` models.
- Portfolio values after a trade equal the pre-trade values plus the expected delta.
- Error responses are 4xx and portfolio state is unchanged.

### watchlist-market-ui

Requirement: Routes `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}` with duplicate adds handled without duplicate rows.
Level: integration
Test file: finally/backend/tests/test_watchlist_api.py
Bead ID: fin-5g5
Phase: watchlist-market-ui
Scenarios:
- `GET /api/watchlist` returns the seeded ten tickers with latest prices, previous price, change and change percent.
- `POST /api/watchlist` adds a new ticker and it appears in the subsequent GET.
- Duplicate `POST /api/watchlist` for an existing ticker is rejected or handled cleanly with no duplicate row.
- `DELETE /api/watchlist/{ticker}` removes the ticker; a follow-up GET no longer lists it.
- `DELETE /api/watchlist/{ticker}` for an unknown ticker returns 4xx and leaves the ten-row list unchanged (state-unchanged case; route implemented by fin-m08).
Assertions:
- Status codes and response shapes match the watchlist models.
- Watchlist row count is ten after seed, eleven after add, nine after remove, and unchanged after a duplicate add.
- Unknown-ticker DELETE returns a 4xx status and a subsequent GET still lists exactly ten tickers.


### watchlist-market-ui
Requirement: Frontend `Watchlist`, `MarketOverview`, `Header`, `Sidebar`, `PriceChart` render live ticker rows with `$` prices, flash animation, sparklines, add/remove controls, and clicking a ticker selects the chart.
Level: ui
Test file: finally/test/specs/watchlist.spec.ts
Bead ID: fin-82q
Phase: watchlist-market-ui
Scenarios:
- Type `PYPL` into the add-ticker control and submit → `PYPL` row appears.
- Remove `AAPL` → `AAPL` disappears and nine rows remain.
- Re-adding `AAPL` shows an error or prevents a duplicate.
- After an SSE push, a price element briefly receives a green/red flash class.
- Each ticker row contains an SVG/canvas sparkline.
- Header (bead fin-cto): `FinAlly` heading is visible and the connection-status element with its aria-label is visible.
- Sidebar (bead fin-a2d): renders as a landmark with its spec data-testid visible on the page.
- MarketOverview (bead fin-4t0): one row per tracked ticker with a numeric price; after a live SSE update the displayed price text changes within 5s.
- PriceChart (bead fin-o24): clicking `AAPL` then `MSFT` in the watchlist switches the chart container label from `AAPL` to `MSFT`.
- Page object (bead fin-3iv, Watchlist bead fin-06t): add and remove controls are driven by real clicks and typing, not static reads.
Assertions:
- Ticker text visible/hidden state matches the performed action in the real browser DOM.
- At least one price matches `$[\d,.]+`.
- Flash class observed on the updated price and a sparkline element exists per row.
- Header heading text equals `FinAlly` and the connection-status element is visible; Sidebar landmark is visible.
- MarketOverview row count equals 10 and at least one price text differs from its pre-update value within 5s.
- PriceChart container label text equals the last clicked ticker after each selection.

### portfolio-visualisation-trading

Requirement: Manual trade flow end to end: buy/sell update cash, positions, total value and record snapshots; insufficient cash and overselling rejected.
Level: integration
Test file: finally/backend/tests/test_trading_flow.py
Bead ID: fin-xvk
Phase: portfolio-visualisation-trading
Scenarios:
- Buy 10 AAPL then sell 5 → position quantity 5, cash equals the expected net, portfolio value updated.
- Buy with cost above cash → 4xx error, cash and positions unchanged.
- Sell more than owned → 4xx error, position unchanged.
- Two trades recorded → `/api/portfolio/history` returns at least two snapshots.
Assertions:
- Cash/quantity arithmetic on each response equals the expected values.
- Error responses are 4xx and state reads back unchanged.
- History snapshot count increases with trades; each entry carries `total_value` and a timestamp.


### portfolio-visualisation-trading
Requirement: `PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap` render with the spec `data-testid` values and the browser trade workflow works.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: fin-vh4
Phase: portfolio-visualisation-trading
Scenarios:
- Buy 10 `AAPL` through the trading panel → cash decreases by `10 × price` and the position row shows quantity 10.
- Sell 5 `AAPL` → cash increases and position quantity drops to 5.
- Buy 999999 → inline error shown and cash unchanged.
- Sell 999999 → inline error shown and position unchanged.
Assertions:
- `getByTestId('cash-balance')` text changes by the expected amount; `positions-table` row shows the expected quantity.
- Error message text is visible and displayed cash/quantity are unchanged.


### portfolio-visualisation-trading
Requirement: Portfolio visualisations — PositionsTable, PortfolioHeatmap, PnlChart and PortfolioSummary — render spec `data-testid` elements sized/colored by P&L from live portfolio data.
Level: ui
Test file: finally/test/specs/portfolio.spec.ts
Bead ID: fin-5cj
Phase: portfolio-visualisation-trading
Scenarios:
- Positions table shows ticker, quantity, avg cost after a buy.
- `portfolio-heatmap` renders treemap rectangles tinted green for profit / red for loss.
- `pnl-chart` renders canvas/SVG with data points from `/api/portfolio/history`.
- Fresh start shows `$10,000` total value and no position rows.
Assertions:
- `getByTestId('portfolio-heatmap')` contains SVG/canvas rectangle elements with green/red fill.
- `getByTestId('pnl-chart')` contains a chart element with plotted data.
- `getByTestId('portfolio-summary')` shows total equity, cash and unrealized P&L.

### ai-trading-assistant

Requirement: `POST /api/chat` injects live prices/portfolio context, returns clean natural-language text, parses multi-key structured output, auto-executes valid trades and watchlist changes, surfaces validation errors, and is deterministic under `LLM_MOCK=true`.
Level: integration
Test file: finally/backend/tests/test_llm.py
Bead ID: pending
Phase: ai-trading-assistant
Scenarios:
- With `LLM_MOCK=true`, `POST /api/chat` returns a deterministic non-empty `message` and never a raw `{...}` JSON string.
- Prompt context includes live watchlist prices and current portfolio state.
- Parser extracts reply from `reply`, `response`, `message`, `content`, `action`, `error`, `suggestion` keys.
- A trade in the LLM output auto-executes through the portfolio engine and is reported as a human-readable confirmation.
- Malformed LLM output is handled without a 500; a failing trade (insufficient cash/oversell) surfaces the validation error.
Assertions:
- Response JSON contains `message` plus an `actions`/fills list; no raw JSON braces in `message`.
- Portfolio/cash state changes only for valid auto-executed trades; invalid ones leave state unchanged.
- Two identical mock calls return identical structure.


### ai-trading-assistant
Requirement: `ChatAssistant.tsx` sanitizes/unwraps stringified JSON so raw `{...}` never renders, and shows the thinking indicator while pending.
Level: unit
Test file: finally/frontend/components/ChatAssistant.test.tsx
Bead ID: pending
Phase: ai-trading-assistant
Scenarios:
- Rendering an assistant message containing stringified JSON shows the natural-language reply only.
- While a request is pending, the `Copilot is thinking...` indicator is rendered.
- A `✓ Trade Fill: SIDE QTY TICKER` badge is rendered for an executed action.
Assertions:
- No rendered bubble text matches `^\s*[\{\[].*[\}\]]\s*$`.
- Loading indicator present before resolution and removed after.
- Badge text matches `✓ Trade Fill`.

### application-polish

Requirement: `page.tsx` mounts all eight core components simultaneously and the complete chat, SSE, navigation and happy-path journeys work against the live app.
Level: ui
Test file: finally/test/specs/mvp.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- Load → ten tickers visible → buy 5 AAPL → verify position → sell 3 AAPL → verify cash → add PYPL → remove NFLX → chat "What's my portfolio?" → verify reply → verify heatmap.
Assertions:
- Each step's resulting DOM state (cash, position row, watchlist rows, chat reply, heatmap element) is asserted against real content, not HTTP 200 alone.


### application-polish
Requirement: AI chat panel behaviour (send, response, trade/watchlist execution via chat, mock determinism, loading spinner) and SSE streaming/reconnection plus ticker-selection navigation.
Level: ui
Test file: finally/test/specs/chat.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- Type "What's my portfolio value?" and send → user message shown, input cleared, non-empty assistant reply (never raw JSON).
- "Buy 5 AAPL" → confirmation + `✓ Trade Fill: BUY 5 AAPL` badge and portfolio updated.
- "Add TSLA to watchlist" → confirmed and TSLA present in watchlist.
- `Copilot is thinking...` visible while pending; Enter key and Send button both submit; thread auto-scrolls.
Assertions:
- Chat bubbles contain real text; assistant text does not start with `{`.
- Trade badge present and cash/position reflect the executed trade.


### application-polish
Requirement: SSE streaming over `GET /api/stream/prices` updates ticker prices within seconds, reconnects automatically after disconnect, and reflects connection state in the header indicator.
Level: ui
Test file: finally/test/specs/sse.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- `EventSource` connects and `connection-status` turns green.
- Within 5s at least one ticker price changes; within 10s at least three tickers change.
- After a server restart, SSE reconnects automatically and status returns green.
Assertions:
- `connection-status` has the connected state class/dot when streaming.
- Displayed price text differs from the previously captured value within the timeout window.


### application-polish
Requirement: Clicking a ticker selects it for the price chart and trading panel input and highlights the active row.
Level: ui
Test file: finally/test/specs/navigation.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- Click `AAPL` → price chart displays `AAPL`.
- Click `AAPL` then `MSFT` → chart switches to `MSFT`.
- Selected ticker row receives an active visual indicator and populates the trading ticker input.
Assertions:
- Chart container (`/price chart/i`) text/label matches the selected ticker.
- Active row has the active class/aria state; trading panel ticker input value equals the selection.

### testing-release

Requirement: Full API integration coverage — status codes, response shapes, error handling across every canonical route.
Level: integration
Test file: finally/backend/tests/test_api.py
Bead ID: pending
Phase: testing-release
Scenarios:
- All nine canonical routes exist with the exact verbs/paths in the SPEC table (no aliases or extra routes).
- Responses conform to the `schemas.py` models; invalid payloads and business-rule violations return 4xx with explanatory messages.
- `GET /` returns the exported dashboard or 503 diagnostic when missing.
Assertions:
- Route table introspection matches the canonical path set verbatim.
- Status codes and decoded JSON keys/types match the schemas.
- 4xx responses carry a non-empty error message and do not mutate state.


### testing-release
Requirement: Dashboard content/responsive composition and full Chromium golden path with zero failures, zero skips, and zero console/asset 404 errors.
Level: ui
Test file: finally/test/specs/dashboard.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- Fresh load shows `FinAlly`, `$10,000`, page title containing `FinAlly`, and all ten default tickers, served as the built Next.js static export (not a 503 diagnostic and not a placeholder page).
- Prices carry a `$` prefix; `connection-status` is visible; body background is dark (`#0d1117`/`#1a1a2e` range).
- Simultaneous composition: `FinAlly` heading, `connection-status`, `cash-balance`, Watchlist, Market overview, price chart, `portfolio-summary`, `positions-table`, `trading-panel`, Chat assistant.
- Cash balance changes after a trade.
Assertions:
- All listed elements visible with real text content in the DOM.
- Computed body background color matches the dark theme palette.
- No console errors and no 404s for `/_next/static/*` during the run.


### testing-release
Requirement: Root smoke and end-to-end user journeys execute through the real browser against the running app with zero failures and zero skips.
Level: ui
Test file: finally/test/e2e.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- Root smoke: app boots, dashboard renders, API helpers confirm portfolio and watchlist state.
- End-to-end user journey with real clicks/typing asserting resulting DOM/API state changes.
Assertions:
- `npx playwright test --project=chromium` exits 0 with zero failed and zero skipped tests.
- At least one test drives a real browser interaction and asserts the resulting DOM/API state change.

### portfolio-visualisation-trading
Requirement: TradingPanel quick-select buttons set quantity to 1, 5, 10, 50; clicking a watchlist ticker populates the trading ticker input.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: fin-lct
Phase: portfolio-visualisation-trading
Scenarios:
- Click quick-select `10` → quantity input reads `10`; repeat for `1`, `5`, `50`.
- Click watchlist ticker `MSFT` → trading ticker input value becomes `MSFT`.
Assertions:
- Quantity input value equals the clicked quick-select amount after each click.
- Trading ticker input value equals the clicked watchlist ticker.

### portfolio-visualisation-trading
Requirement: A successful trade shows an inline confirmation naming side, quantity and ticker; a rejected trade shows the server error and leaves the quantity input unchanged.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: fin-lct
Phase: portfolio-visualisation-trading
Scenarios:
- Buy 5 AAPL → inline status names BUY, 5 and AAPL.
- Buy 999999 AAPL → inline error shown and quantity input still reads 999999.
Assertions:
- `trade-status` text contains `BUY`, `5`, `AAPL` after success.
- `trade-status` shows the server error text after rejection; quantity input value unchanged.

### portfolio-visualisation-trading
Requirement: PositionsTable renders avg cost and current price with `$` and two decimals, one row per position, and zero data rows when empty.
Level: ui
Test file: finally/test/specs/portfolio.spec.ts
Bead ID: fin-5zn
Phase: portfolio-visualisation-trading
Scenarios:
- Fresh start: positions table has no data rows.
- Buy 10 AAPL → one row showing AAPL, quantity 10, avg cost `$xxx.xx`.
Assertions:
- Row count is 0 on a fresh seed (no placeholder row).
- Avg cost and current price text match `^\$\d[\d,]*\.\d{2}$`.

### portfolio-visualisation-trading
Requirement: PortfolioSummary shows total value, cash and unrealized P&L with a sign and green or red tint.
Level: ui
Test file: finally/test/specs/portfolio.spec.ts
Bead ID: fin-ea7
Phase: portfolio-visualisation-trading
Scenarios:
- Fresh start: total value `$10,000` and P&L zero with neutral tint.
- After a buy at a price below current, P&L shows a `+` sign with green tint.
Assertions:
- `portfolio-total-value` text equals `$10,000.00` on fresh seed.
- Positive unrealized P&L text starts with `+` and has green class; negative has red class.

### portfolio-visualisation-trading
Requirement: PnlChart has a non-empty state with one snapshot and a non-zero chart size with two or more snapshots.
Level: ui
Test file: finally/test/specs/portfolio.spec.ts
Bead ID: fin-e4w
Phase: portfolio-visualisation-trading
Scenarios:
- Fresh seed (one snapshot): chart container renders a canvas/SVG, not blank.
- After two trades: chart bounding box width and height are greater than zero and plotted points exist.
Assertions:
- `pnl-chart` contains a canvas or svg element on a fresh seed.
- `pnl-chart` boundingBox width > 0 and height > 0 after two trades.

### portfolio-visualisation-trading
Requirement: PortfolioHeatmap sizes rectangles proportional to market value, tints by P&L sign, and renders none with no positions.
Level: ui
Test file: finally/test/specs/portfolio.spec.ts
Bead ID: fin-3qu
Phase: portfolio-visualisation-trading
Scenarios:
- Fresh start: heatmap has zero rectangles.
- Buy two tickers of different value → larger position rectangle has proportionally larger area.
Assertions:
- Rectangle count is 0 with no positions.
- Area ratio of two rectangles is within 5% of the market value ratio.
- Profit rectangles fill green; loss rectangles fill red.

### portfolio-visualisation-trading
Requirement: Backend trade rejection leaves quantity and cash unchanged, and each successful buy or sell adds one history snapshot.
Level: integration
Test file: finally/backend/tests/test_trading_flow.py
Bead ID: fin-xvk
Phase: portfolio-visualisation-trading
Scenarios:
- Buy with cost above cash returns 4xx; cash and positions unchanged.
- Each successful trade adds one history snapshot.
Assertions:
- Status 4xx on rejection; response state reads back identical.
- History count increases by one per trade.
