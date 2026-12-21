# Implementation plan — phase `project-foundation-support` (FinAlly)

Scope is limited to the 10 `required_files` of the active phase. Phase gate (exact SPEC command):

```
test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)
```

Bead map order below puts unresolved debt first (missing `seed.py`, `test_schema.py`, `.env.example`), then files needing verification, and already-green artifacts last.

## Bead map

### fin-8ho: finally/backend/app/db/seed.py
- Scope: Lazy seed module for SQLite (SPEC `docs/specs/database-and-portfolio.md` §1 and §3). Provides idempotent seeding used when the DB is created/empty.
- Architecture: architecture.md "Database" bullet and "Docker & Deployment" runtime notes; `seed.py` must not import `finally/backend/app/db/connection.py` (delivered by a later phase).
- Interfaces: writes exactly one `users_profile` row with `id="default"`, `cash_balance=10000.0`; ten `watchlist` rows for `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX` with `user_id="default"`. Must be callable against a `sqlite3.Connection` and be safe to call twice (UNIQUE(user_id, ticker) tolerance / INSERT OR IGNORE), no CLI/migration step.
- Depends on: finally/backend/app/db/schema.sql (table/column definitions from `fin-oip`)
- Consumed by: finally/backend/tests/test_schema.py (`fin-eg2`); later phases call seed from lazy init.
- Acceptance:
  - Seeding an empty database creates the `default` profile with `cash_balance=10000.0` and exactly the ten SPEC tickers; no other tickers/rows.
  - Re-running the seed does not duplicate rows or change the `$10,000` balance.
  - `seed.py` imports only the standard library (`sqlite3`, `uuid`, `datetime`) — no import of `app.db.connection`; a test that seeds via `sqlite3` directly passes.
  - No placeholder/stub body; real SQL inserts against the schema tables.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/db/seed.py)`

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: Unit tests for schema/seed behaviour (SPEC §1–§3), readable without later-phase modules. This test file is the active phase gate's pytest target (`uv run pytest tests/test_schema.py -q`).
- Architecture: architecture.md phase `project-foundation-support` note: "`test_schema.py` must read `finally/backend/app/db/schema.sql` directly through the standard `sqlite3` module and must not import `finally/backend/app/db/connection.py`".
- Interfaces: pytest tests that execute `schema.sql` against an in-memory `sqlite3.connect(":memory:")` using `Path(__file__).resolve().parents[1] / "app" / "db" / "schema.sql"` and then call the seed function from `app.db.seed`.
- Depends on: finally/backend/app/db/schema.sql (`fin-oip`), finally/backend/app/db/seed.py (`fin-8ho`)
- Consumed by: active phase verification command; later phases extend coverage but this file stays self-contained.
- Acceptance (mapped to SPEC `database-and-portfolio.md`):
  - Test that executing `schema.sql` creates all six tables: `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`.
  - Test that every table has a `user_id` column (users_profile id/columns as SPEC defines) and the SPEC columns/constraints exist: `users_profile(cash_balance default 10000.0)`, `UNIQUE(user_id, ticker)` on `watchlist` and `positions`, `trades.side`, `chat_messages.role/actions/text`.
  - Test that duplicate `(user_id, ticker)` inserts into `watchlist` are rejected by the UNIQUE constraint; and that `watchlist`/`positions` allow same ticker for different users.
  - Test default seed: one profile `id="default"` with `cash_balance == 10000.0`; exactly ten watchlist rows equal to `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX` for `user_id="default"`.
  - Test lazy/idempotent re-seed: calling seed twice leaves counts unchanged (1 profile, 10 watchlist rows, 10000.0 cash).
  - Tests assert rendered values/rows (not `assert True` or import-only); no import of `app.db.connection` (import would fail in this phase and is forbidden).
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-5k2: finally/.env.example
- Scope: Committed runtime configuration template copied to `finally/.env` (TECH_STACK "Key Boundaries"; SPEC env precedence rule).
- Architecture: architecture.md Docker & Deployment (`docker run ... --env-file .env finally`); SPEC §4 environment precedence: scripts must not overwrite caller-exported vars with placeholder defaults.
- Interfaces: plain `KEY=value` lines for at least `OPENROUTER_API_KEY=`, `LLM_MOCK=false` (or `true` as placeholder comment), `MASSIVE_API_KEY=` — the three env vars named in SPEC; placeholders only, no real secrets, no extra unsupported options.
- Depends on: `<none>`
- Consumed by: finally/scripts/start_mac.sh (`fin-1uy`), finally/docker-compose.yml (`fin-u17`).
- Acceptance:
  - File exists at `finally/.env.example` and defines `OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY` with empty/placeholder values and no live credentials.
  - Values are placeholders suitable for `cp .env.example .env`; no non-SPEC settings added.
- Verify: `test -f finally/.env.example && grep -q '^OPENROUTER_API_KEY=' finally/.env.example && grep -q '^LLM_MOCK=' finally/.env.example && grep -q '^MASSIVE_API_KEY=' finally/.env.example`

### fin-916: finally/Dockerfile
- Scope: Two-stage image (Stage 1 `node:20-slim` frontend builder, Stage 2 `python:3.12-slim` runtime) per architecture.md "Docker & Deployment" verbatim block and SPEC §5. Build context is the repository root.
- Architecture: architecture.md Docker & Deployment code block; COPY inputs limited to paths existing in this phase (`finally/frontend/`, `finally/backend/pyproject.toml`, `finally/backend/uv.lock`, `finally/backend/app`).
- Interfaces: Stage 1 `COPY finally/frontend/ ./`, `RUN npm install --ignore-scripts && npm run build`, export at `/build/finally/frontend/out`; Stage 2 `uv sync --no-dev`, `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out`, `ENV PATH="/app/backend/.venv/bin:${PATH}"`, `EXPOSE 8010`, `ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]` and no separate `CMD`.
- Depends on: finally/frontend/next-env.d.ts (`fin-xsz`) for the frontend tree copied by directory
- Consumed by: finally/docker-compose.yml (`fin-u17`), finally/scripts/start_mac.sh (`fin-1uy`)
- Acceptance:
  - Both stages present with the two base images and the exact WORKDIR/COPY/RUN/ENV/EXPOSE/ENTRYPOINT sequence from architecture.md.
  - No later-phase component path is named as a COPY input (frontend copied as directory only); `uv.lock` is copied alongside `pyproject.toml`.
  - `ENTRYPOINT` matches the SPEC launch command verbatim and there is no `CMD`.
  - Image build succeeds from the repository root using `docker build -f finally/Dockerfile .` (build context is the repository root, per architecture.md).
- Verify: `docker build -f finally/Dockerfile .` (run from repository root)

### fin-u17: finally/docker-compose.yml
- Scope: Optional convenience wrapper reproducing the SPEC run command (SPEC/TECH_STACK: `-v finally-data:/app/db -p 8010:8010 --env-file .env finally`).
- Architecture: architecture.md Docker & Deployment run command; named volume `finally-data` is the runtime DB mount.
- Interfaces: service built from `finally/Dockerfile` with build context `.`; ports `8010:8010`; volume `finally-data:/app/db`; env file `.env`; named volume declaration `finally-data`.
- Depends on: finally/Dockerfile (`fin-916`), finally/.env.example (`fin-5k2`)
- Consumed by: finally/scripts/start_mac.sh (`fin-1uy`) as the underlying container definition.
- Acceptance:
  - `docker compose config` renders with the build context, `8010:8010` port mapping, `finally-data:/app/db` volume, and `.env` env_file.
  - Service runs the real app image (no placeholder command); volume `finally-data` is declared and not removed by stop.
- Verify: `(cd finally && docker compose -f docker-compose.yml config)`

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: Next.js generated TypeScript ambient reference file for the frontend project.
- Architecture: architecture.md Planned file layout (frontend files) and "Docker & Deployment" (copied as part of `finally/frontend/`).
- Interfaces: the standard Next.js `/// <reference types="next" />` / `next/image-types/global` lines; no custom types.
- Depends on: `<none>`
- Consumed by: project `npm run build` (phase gate) and finally/Dockerfile Stage 1.
- Acceptance:
  - File present at `finally/frontend/next-env.d.ts` with the standard Next.js references and compiles with the project tsconfig during `npm run build`.
  - No hand-written app logic added here.
- Verify: `(cd finally/frontend && npm install --ignore-scripts && npm run build)`

### fin-1uy: finally/scripts/start_mac.sh
- Scope: Idempotent macOS/Linux start script wrapping Docker (SPEC §4/§5 start script behaviour).
- Architecture: architecture.md / SPEC §5 "start_mac.sh": preserves caller env vars, builds `frontend/out/index.html` if missing, builds the image if needed, runs `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally` forwarding caller-overridden `OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY` via `-e`, prints `http://localhost:8010`.
- Interfaces: bash script, executable, safe to re-run; sources `.env` without overwriting non-empty exported values (precedence rule).
- Depends on: finally/.env.example (`fin-5k2`), finally/Dockerfile (`fin-916`), finally/docker-compose.yml (`fin-u17`)
- Consumed by: end users (macOS/Linux startup).
- Acceptance:
  - `bash -n` passes; script is executable and idempotent on repeat runs.
  - Does not overwrite non-empty caller env vars with placeholder values; forwards overrides with `-e`.
  - Uses the exact SPEC run arguments (`finally-data:/app/db`, `-p 8010:8010`, `--env-file .env`, image `finally`).
- Verify: `bash -n finally/scripts/start_mac.sh`

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: Idempotent macOS/Linux stop script (SPEC §5): stops and removes the running container without removing the `finally-data` volume.
- Architecture: SPEC §5 stop_mac.sh bullet.
- Interfaces: bash script, executable; safe when no container is running.
- Depends on: finally/Dockerfile (`fin-916`) container/image name
- Consumed by: end users (macOS/Linux shutdown).
- Acceptance:
  - `bash -n` passes and repeated execution succeeds idempotently.
  - Removes the container but never deletes the `finally-data` volume (`docker volume rm` absent).
- Verify: `bash -n finally/scripts/stop_mac.sh`

### fin-oip: finally/backend/app/db/schema.sql
- Scope: SQLite DDL for the six SPEC tables (SPEC `database-and-portfolio.md` §2). Executed directly by `sqlite3` in tests and by lazy init.
- Architecture: architecture.md "Database" bullet; SPEC §2 table definitions.
- Interfaces: CREATE TABLE IF NOT EXISTS for `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages` with the SPEC columns, types, `user_id` defaults `"default"`, `cash_balance` default `10000.0`, `UNIQUE(user_id, ticker)` on `watchlist` and `positions`, `trades.side`, `chat_messages.role/actions`.
- Depends on: `<none>`
- Consumed by: finally/backend/app/db/seed.py (`fin-8ho`), finally/backend/tests/test_schema.py (`fin-eg2`), later-phase `connection.py`.
- Acceptance:
  - DDL executes successfully with Python's stdlib `sqlite3` on an empty database and is idempotent (`IF NOT EXISTS`).
  - All six tables and every column/default/constraint listed in SPEC `database-and-portfolio.md` §2 are present; `watchlist`/`positions` enforce `UNIQUE(user_id, ticker)`.
  - `trades` is append-only by shape (no update logic here); no placeholder/stub SQL.
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-p2g: finally/db/.gitkeep
- Scope: Keeps the host volume mount directory `finally/db/` in the repo while `finally.db` is gitignored (TECH_STACK layout).
- Architecture: architecture.md Planned file layout / SPEC phase `project-foundation-support` deliverables.
- Interfaces: empty placeholder file only.
- Depends on: `<none>`
- Consumed by: finally/Dockerfile runtime volume mount (`/app/db`) and start script `-v finally-data:/app/db`.
- Acceptance:
  - File exists at `finally/db/.gitkeep`; directory `finally/db/` exists and contains no committed database file.
- Verify: `test -f finally/db/.gitkeep`

## Future considerations
- Later phases extend `seed.py`/`test_schema.py` coverage as routes and portfolio engine land; not part of this phase's beads.
