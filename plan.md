# Implementation plan — phase `project-foundation-support`

Scope: implement and verify the machine-facing support half of Phase 1 (Project Foundation). Every bead below maps 1:1 to a path in this phase's `required_files`. Later phases own backend DB connection/repository/market code and must not be planned here.

## Bead map

### fin-oip: finally/backend/app/db/schema.sql
- Scope: Author the SQLite DDL for the six FinAlly tables exactly as specified in `docs/specs/database-and-portfolio.md` §2: `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`.
- Architecture: `architecture.md` lines 9, 32, 342, 368; `docs/specs/database-and-portfolio.md` §2.
- Interfaces: Provides table definitions consumed by later-phase `finally/backend/app/db/connection.py` lazy `init_db` and `repository.py`. Columns/defaults: `users_profile(id TEXT PRIMARY KEY default 'default', cash_balance REAL default 10000.0, created_at TEXT)`; `watchlist(id TEXT PK, user_id TEXT default 'default', ticker TEXT, added_at TEXT, UNIQUE(user_id, ticker))`; `positions(id TEXT PK, user_id TEXT default 'default', ticker TEXT, quantity REAL, avg_cost REAL, updated_at TEXT, UNIQUE(user_id, ticker))`; `trades(id TEXT PK, user_id TEXT default 'default', ticker TEXT, side TEXT check buy/sell, quantity REAL, price REAL, executed_at TEXT)`; `portfolio_snapshots(id TEXT PK, user_id TEXT default 'default', total_value REAL, recorded_at TEXT)`; `chat_messages(id TEXT PK, user_id TEXT default 'default', role TEXT, content TEXT, actions TEXT NULL, created_at TEXT)`. Every table includes `user_id` defaulting to `"default"`.
- Depends on: <none>
- Consumed by: finally/backend/app/db/seed.py (fin-8ho), finally/backend/tests/test_schema.py (fin-eg2), later-phase connection.py/repository.py
- Acceptance:
  - File exists at `finally/backend/app/db/schema.sql`.
  - Defines all six tables with the columns, types, defaults, and UNIQUE(user_id, ticker) constraints listed above.
  - Idempotent DDL (`CREATE TABLE IF NOT EXISTS`) so lazy `init_db` can execute it repeatedly.
  - No authentication/users table, no extra convenience tables not in the spec.
- Verify: `test -f finally/backend/app/db/schema.sql`

### fin-8ho: finally/backend/app/db/seed.py
- Scope: Implement lazy default seed logic that inserts the single `"default"` profile with `cash_balance=10000.0` and the ten default watchlist tickers.
- Architecture: `architecture.md` lines 9, 33, 342, 368; `docs/specs/database-and-portfolio.md` §3.
- Interfaces: Calls the schema DDL (via later-phase connection helper) and exposes seed insertion used by lazy init. Default watchlist tickers verbatim: `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX` (count 10). Profile row: `id="default"`, `cash_balance=10000.0`.
- Depends on: finally/backend/app/db/schema.sql (fin-oip)
- Consumed by: finally/backend/tests/test_schema.py (fin-eg2)
- Acceptance:
  - File exists at `finally/backend/app/db/seed.py` and compiles cleanly.
  - Seeds exactly one `users_profile` row (`"default"`, `10000.0`) and exactly ten `watchlist` rows matching the ordered ticker list above.
  - Seeding is lazy/idempotent — re-running against an already-seeded DB does not duplicate the profile or tickers (relies on UNIQUE(user_id, ticker) / existence checks).
  - No manual migration step required by the operator.
- Verify: `.venv/bin/python3 -m compileall -q finally/backend/app/db/seed.py`

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: Backend unit tests proving lazy SQLite initialization, the six-table schema, and the seeded data.
- Architecture: `architecture.md` lines 51, 224, 368; `docs/specs/database-and-portfolio.md` §§1–3.
- Interfaces: Uses a temporary SQLite path; asserts against the schema and seed modules from fin-oip/fin-8ho.
- Depends on: finally/backend/app/db/schema.sql (fin-oip), finally/backend/app/db/seed.py (fin-8ho)
- Consumed by: <none>
- Acceptance:
  - Tests initialize a fresh temp database via the lazy-init path and assert that all six tables exist: `users_profile, watchlist, positions, trades, portfolio_snapshots, chat_messages`.
  - Tests assert the seeded profile has `id == "default"` and `cash_balance == 10000.0`.
  - Tests assert the seeded watchlist contains exactly the ten tickers `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`.
  - Tests assert re-initialization/idempotency does not duplicate seed rows.
  - No trivial always-pass tests (`assert True`, import-only, or empty test bodies).
- Verify: `.venv/bin/python3 -m pytest -v finally/backend/tests/test_schema.py`

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: Provide the checked-in Next.js generated type-reference file required by `tsconfig.json` and copied in Dockerfile Stage 1.
- Architecture: `architecture.md` lines 64, 392, 420; `docs/specs/delivery-phases.md` Phase 1.
- Interfaces: Contains the standard Next.js reference to `next` and `next/image-types/global`; must not break `npm run build` / TypeScript resolution.
- Depends on: <none>
- Consumed by: finally/Dockerfile (fin-916 Stage 1 COPY), frontend `npm run build`
- Acceptance:
  - File exists at `finally/frontend/next-env.d.ts`.
  - Contains the standard Next.js type reference directives; `(cd finally/frontend && npm run build)` still succeeds with it present.
  - No stub/placeholder HTML or content in this file (it is a type declaration only).
- Verify: `test -f finally/frontend/next-env.d.ts`

### fin-916: finally/Dockerfile
- Scope: Two-stage Docker build producing the single FinAlly runtime image on port 8010.
- Architecture: `architecture.md` lines 83, 342, 390–430; `docs/TECH_STACK.md` §5; `docs/specs/delivery-phases.md` Phase 1.
- Interfaces: Stage 1 `node:20-slim` builds the static export to `frontend/out/`; Stage 2 `python:3.12-slim` installs `uv`, sets `WORKDIR /app/backend`, copies backend sources and `COPY --from=frontend /frontend/out /app/frontend/out`, `EXPOSE 8010`, `CMD uvicorn app.main:app --host 0.0.0.0 --port 8010`. Must not depend on `finally/backend/uv.lock` (lockfile is owned by `core-market-infrastructure`).
- Depends on: finally/frontend/next-env.d.ts (fin-xsz)
- Consumed by: finally/docker-compose.yml (fin-u17), finally/scripts/start_mac.sh (fin-1uy)
- Acceptance:
  - File exists at `finally/Dockerfile` with exactly the two stages/base images above.
  - Stage 1 copies frontend sources including `next-env.d.ts` and runs `npm run build` to produce `frontend/out/`.
  - Stage 2 copy line maps `/frontend/out` to `/app/frontend/out` (matching `parents[2] / "frontend" / "out"`), `WORKDIR /app/backend`, exposes `8010`, and the CMD launches uvicorn on port `8010`.
  - Does not reference a missing future-phase `uv.lock` in a way that breaks the Phase 1 build.
- Verify: `cd finally && docker build -f Dockerfile .`

### fin-u17: finally/docker-compose.yml
- Scope: Convenience compose wrapper defining the single `finally` service.
- Architecture: `architecture.md` lines 84, 400; `docs/TECH_STACK.md` §5.
- Interfaces: Service `finally` builds from `./Dockerfile`, publishes `8010:8010`, mounts named volume `finally-data:/app/db`, and consumes the operator env file.
- Depends on: finally/Dockerfile (fin-916)
- Consumed by: finally/scripts/start_mac.sh (fin-1uy)
- Acceptance:
  - File exists at `finally/docker-compose.yml` and passes `docker compose -f docker-compose.yml config`.
  - Defines one `finally` service building from the Dockerfile, port `8010:8010`, volume `finally-data:/app/db`, and an env_file reference.
  - Declares the named volume `finally-data`.
- Verify: `cd finally && docker compose -f docker-compose.yml config`

### fin-5k2: finally/.env.example
- Scope: Committed environment template for all recognised variables.
- Architecture: `architecture.md` lines 85, 399; `docs/TECH_STACK.md` §4.
- Interfaces: Declares `OPENROUTER_API_KEY`, `MASSIVE_API_KEY` (empty default → GBM simulator), `LLM_MOCK=false`, and `FRONTEND_OUT_DIR`.
- Depends on: <none>
- Consumed by: finally/scripts/start_mac.sh (fin-1uy)
- Acceptance:
  - File exists at `finally/.env.example`.
  - Contains all four recognised variables (`OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK`, `FRONTEND_OUT_DIR`) with the documented defaults (empty `MASSIVE_API_KEY`, `LLM_MOCK=false`).
  - Contains no real secrets.
- Verify: `test -f finally/.env.example`

### fin-1uy: finally/scripts/start_mac.sh
- Scope: Idempotent macOS/Linux launch script wrapping Docker build+run with the correct volume and port.
- Architecture: `architecture.md` lines 88, 401; `docs/TECH_STACK.md` §4–5.
- Interfaces: Builds the image, runs the container mapping `finally-data:/app/db` and `8010:8010`, sources `.env` without overwriting non-empty caller-exported variables (environment precedence rule).
- Depends on: finally/Dockerfile (fin-916), finally/docker-compose.yml (fin-u17), finally/.env.example (fin-5k2)
- Consumed by: <none>
- Acceptance:
  - File exists at `finally/scripts/start_mac.sh` and passes `bash -n`.
  - Builds and runs the container with `finally-data` volume and `8010:8010` port mapping.
  - Preserves caller-exported env vars (sourcing `.env` must not overwrite non-empty existing variables with placeholder defaults).
  - Safe to re-run (idempotent).
- Verify: `bash -n finally/scripts/start_mac.sh`

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: Idempotent macOS/Linux stop script that stops the running FinAlly container cleanly.
- Architecture: `architecture.md` lines 89, 401.
- Interfaces: Stops/removes the FinAlly container without destroying the `finally-data` volume.
- Depends on: finally/scripts/start_mac.sh (fin-1uy)
- Consumed by: <none>
- Acceptance:
  - File exists at `finally/scripts/stop_mac.sh` and passes `bash -n`.
  - Stops the container cleanly while leaving the `finally-data` volume intact.
  - Safe to run when no container is running (idempotent).
- Verify: `bash -n finally/scripts/stop_mac.sh`

### fin-7nj: finally/db/.gitkeep
- Scope: Placeholder so the runtime volume-mount directory `finally/db/` exists in the repository while `finally.db` stays gitignored.
- Architecture: `architecture.md` lines 87, 398; `docs/TECH_STACK.md` §2.
- Interfaces: Empty marker file; directory maps to `/app/db` in the container.
- Depends on: <none>
- Consumed by: <none>
- Acceptance:
  - File exists at `finally/db/.gitkeep`.
  - `finally/db/` exists as tracked directory; `finally.db` remains excluded by `.gitignore`.
- Verify: `test -f finally/db/.gitkeep`

## Verification queue

Shared gate for this phase:
`test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)`

All ten beads are currently open/unimplemented, so the queue order above is dependency-first: schema → seed → tests → frontend type file → Dockerfile → compose → env → start → stop → gitkeep. No bead is already green while another still turns the shared gate red.

## Future considerations
- Windows PowerShell start/stop scripts (`start_windows.ps1`, `stop_windows.ps1`) and `finally/.gitignore` belong to `application-polish`; not in scope here.
- `uv.lock` generation/ownership belongs to `core-market-infrastructure`.
