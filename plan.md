# Implementation plan — phase `project-foundation-support` (FinAlly)

Scope is limited to the 10 `required_files` of the active phase. Phase gate (exact SPEC command):

```
test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)
```

Current on-disk state (verified this session): MISSING `finally/backend/app/db/seed.py`, `finally/backend/tests/test_schema.py`, `finally/.env.example`. PRESENT but drifting from architecture.md: `finally/Dockerfile` (currently a single-context variant with `COPY frontend/`, `CMD`, no `ENTRYPOINT`), `finally/docker-compose.yml` (currently the Playwright test harness, not the app compose), `finally/scripts/start_mac.sh` (runs uvicorn locally, not the SPEC `docker run` command), `finally/scripts/stop_mac.sh` (kills a port PID, not the container). Already conforming: `finally/frontend/next-env.d.ts`, `finally/db/.gitkeep`, `finally/backend/app/db/schema.sql`.

Phase dependency note: the project lockfile is produced as a tool output by the already-completed `project-foundation` phase's `uv sync`, per architecture.md Requirements (`project-foundation`). It is therefore available as a build input to `finally/Dockerfile` in this phase and is not a dependency on any future phase. `finally/Dockerfile` depends only on files already owned by this phase or produced by the completed prior phase.

Bead map order puts unresolved debt first (missing files), then files that still fail their SPEC/architecture contract, and already-green artifacts last, so the shared gate never closes green-first.

## Bead map

### fin-8ho: finally/backend/app/db/seed.py
- Scope: Lazy seed module for SQLite (SPEC `docs/specs/database-and-portfolio.md` §1 and §3). Idempotent seeding used when the DB is created/empty. File is currently MISSING — top priority.
- Architecture: architecture.md "Overview" database bullet and phase note for `project-foundation-support`: "`finally/backend/app/db/seed.py` must likewise not import `finally/backend/app/db/connection.py`" (delivered later by database-portfolio-engine).
- Interfaces: callable against a `sqlite3.Connection` (e.g. `seed(conn)`); writes exactly one `users_profile` row with `id="default"` and `cash_balance=10000.0`; inserts exactly ten `watchlist` rows for `user_id="default"`: `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`. Tolerates re-execution (INSERT OR IGNORE against `UNIQUE(user_id, ticker)`), no CLI or migration step.
- Depends on: finally/backend/app/db/schema.sql (`fin-oip`)
- Consumed by: finally/backend/tests/test_schema.py (`fin-eg2`); later-phase lazy init calls seed from connection/init path.
- Acceptance:
  - Seeding an empty database creates the `default` profile with `cash_balance == 10000.0` and exactly the ten SPEC tickers, no extra rows.
  - Re-running the seed leaves counts unchanged (1 profile, 10 watchlist rows) and the `$10,000` balance unchanged.
  - Imports only the standard library (`sqlite3`, `uuid`/stdlib helpers) — no import of `app.db.connection`; runs cleanly under plain `sqlite3` in this phase.
  - Real SQL inserts against the schema tables (no stub/placeholder body).
- Verify: `(cd finally/backend && uv run python -m compileall -q app/db/seed.py)`

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: Unit tests for schema and seed behaviour (SPEC `database-and-portfolio.md` §1–§3). This file is the active phase gate's pytest target (`uv run pytest tests/test_schema.py -q`). Currently MISSING.
- Architecture: architecture.md phase note for `project-foundation-support`: "`finally/backend/tests/test_schema.py` must read `finally/backend/app/db/schema.sql` directly through the standard `sqlite3` module and must not import `finally/backend/app/db/connection.py`, which is delivered later by database-portfolio-engine".
- Interfaces: pytest tests opening `sqlite3.connect(":memory:")`, executing `Path(__file__).resolve().parents[1] / "app" / "db" / "schema.sql"`, then calling `seed` from `app.db.seed`.
- Depends on: finally/backend/app/db/schema.sql (`fin-oip`), finally/backend/app/db/seed.py (`fin-8ho`)
- Consumed by: active phase gate (`uv run pytest tests/test_schema.py -q`); `file_dependencies` in SPEC delivery contract: `test_schema.py: [schema.sql, seed.py]`.
- Acceptance (each bullet maps to a SPEC functional requirement):
  - Executing `schema.sql` creates all six tables: `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages` (SPEC §2).
  - Schema columns/defaults/constraints match SPEC §2: `users_profile(id default 'default', cash_balance default 10000.0)`, every table has `user_id` default `'default'`, `UNIQUE(user_id, ticker)` on `watchlist` and `positions`, `trades.side`, `chat_messages.role/content/actions` (SPEC §2).
  - Duplicate `(user_id, ticker)` watchlist insert is rejected by the UNIQUE constraint; same ticker is allowed for a different `user_id` (SPEC §2 multi-user-ready constraint).
  - Default seed (SPEC §3): one profile `id="default"` with `cash_balance == 10000.0`; exactly ten watchlist rows for `user_id="default"` equal to `AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`.
  - Idempotent re-seed (SPEC §1 lazy init): seeding twice leaves 1 profile and 10 watchlist rows with `cash_balance == 10000.0`.
  - Assertions check real rows/values (never `assert True` / import-only); no import of `app.db.connection`.
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-5k2: finally/.env.example
- Scope: Committed runtime configuration template copied to `finally/.env` (TECH_STACK §2 Key Boundaries, §4 Environment Variables). Currently MISSING.
- Architecture: architecture.md Docker & Deployment (`docker run ... --env-file .env finally`); TECH_STACK §4 "Environment Precedence Rule".
- Interfaces: plain `KEY=value` lines for exactly the SPEC env vars: `OPENROUTER_API_KEY=your-openrouter-api-key-here`, `MASSIVE_API_KEY=`, `LLM_MOCK=false` — placeholders only, no live secrets, no extra non-SPEC settings.
- Depends on: `<none>`
- Consumed by: finally/scripts/start_mac.sh (`fin-1uy`), finally/.env consumed by `--env-file .env` in the SPEC run command.
- Acceptance:
  - File exists at `finally/.env.example` and defines `OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY` with placeholder/empty values and no live credentials (TECH_STACK §4 block verbatim).
  - Suitable for `cp .env.example .env`; no non-SPEC settings added.
- Verify: `test -f finally/.env.example && grep -q '^OPENROUTER_API_KEY=' finally/.env.example && grep -q '^LLM_MOCK=' finally/.env.example && grep -q '^MASSIVE_API_KEY=' finally/.env.example`

### fin-916: finally/Dockerfile
- Scope: Two-stage image replacing the current drifting file. Must match architecture.md "Docker & Deployment" verbatim block (build context is the repository root).
- Architecture: architecture.md lines 419–437 verbatim Dockerfile and lines 398–417 narrative.
- Interfaces: Stage 1 `FROM node:20-slim AS frontend-builder`, `WORKDIR /build/finally/frontend`, `COPY finally/frontend/ ./`, `RUN npm install --ignore-scripts && npm run build`; Stage 2 `FROM python:3.12-slim`, `RUN pip install --no-cache-dir uv`, `WORKDIR /app/backend`, `COPY finally/backend/pyproject.toml` plus the project lockfile produced by the prior phase's `uv sync`, `COPY finally/backend/app ./app`, `RUN uv sync --no-dev`, `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out`, `ENV PATH="/app/backend/.venv/bin:${PATH}"`, `EXPOSE 8010`, `ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]`, with **no** `CMD` and **no** `RUN mkdir -p /app/db` variant.
- Depends on: finally/frontend/next-env.d.ts (`fin-xsz`) for the copied frontend tree; the project lockfile is a tool output of the already-completed `project-foundation` phase (`uv sync`), not a future-phase dependency.
- Consumed by: SPEC run command `docker build -f finally/Dockerfile .` and `finally/scripts/start_mac.sh` (`fin-1uy`).
- Acceptance:
  - Both stages present with the exact base images, stage name `frontend-builder`, WORKDIR `/build/finally/frontend` and `/app/backend`, and the exact COPY/RUN/ENV/EXPOSE/ENTRYPOINT sequence from architecture.md.
  - Frontend copied only as a directory (`COPY finally/frontend/ ./`) — no later-phase component path named as a COPY input; the prior-phase lockfile is copied alongside `pyproject.toml` per architecture.md.
  - Export handoff path `/build/finally/frontend/out` → `/app/frontend/out` matches `parents[2] / "frontend" / "out"` resolution.
  - `ENTRYPOINT` matches the SPEC launch command verbatim (`uvicorn app.main:app --host 0.0.0.0 --port 8010`) and there is no separate `CMD`.
- Verify: `test -f finally/Dockerfile && grep -q 'AS frontend-builder' finally/Dockerfile && grep -q 'ENTRYPOINT \["uvicorn", "app.main:app"' finally/Dockerfile && ! grep -q '^CMD' finally/Dockerfile`

### fin-u17: finally/docker-compose.yml
- Scope: Replace the current drift (the Playwright test harness compose, which belongs to `finally/test/docker-compose.test.yml` in testing-release) with the optional app convenience wrapper around the SPEC run command.
- Architecture: architecture.md Docker & Deployment run command `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally`; TECH_STACK §2 lists `docker-compose.yml` as optional convenience wrapper.
- Interfaces: one service building from `finally/Dockerfile` with build context `.` (repo root), ports `8010:8010`, volume `finally-data:/app/db`, `env_file: .env`, and a top-level named volume `finally-data`; must **not** be the playwright harness.
- Depends on: finally/Dockerfile (`fin-916`), finally/.env.example (`fin-5k2`)
- Consumed by: SPEC run workflow; end users starting the container.
- Acceptance:
  - `docker compose config` renders the app service with build context `.`/dockerfile `finally/Dockerfile`, `8010:8010` port mapping, `finally-data:/app/db` mount, and `.env` env_file.
  - Named volume `finally-data` is declared; no placeholder command overriding the image ENTRYPOINT; no playwright/test service remains here.
- Verify: `(cd finally && docker compose -f docker-compose.yml config)`

### fin-1uy: finally/scripts/start_mac.sh
- Scope: Idempotent macOS/Linux start script implementing SPEC §5 start script behaviour; replace the current script, which runs uvicorn locally instead of the Docker run command.
- Architecture: TECH_STACK §5 Start/Stop Scripts + §4 Environment Precedence Rule; architecture.md Docker & Deployment run command.
- Interfaces: bash (`set -euo pipefail`), executable; preserve caller-exported `OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY` so `.env` never overwrites non-empty exported values and forward overrides via `docker run -e`; build `frontend/out/index.html` via `(cd frontend && npm run build)` if missing; build the image `finally` if needed; run exactly `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally` with forwarded `-e` overrides; print `http://localhost:8010`.
- Depends on: finally/.env.example (`fin-5k2`), finally/Dockerfile (`fin-916`), finally/docker-compose.yml (`fin-u17`)
- Consumed by: end users (macOS/Linux startup).
- Acceptance:
  - `bash -n` passes; script is executable and idempotent on repeat runs.
  - Does not overwrite non-empty caller env vars with placeholder defaults; forwards overrides with `-e`.
  - Uses the exact SPEC run arguments (`-v finally-data:/app/db`, `-p 8010:8010`, `--env-file .env`, image `finally`) and prints `http://localhost:8010`.
- Verify: `bash -n finally/scripts/start_mac.sh`

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: Idempotent macOS/Linux stop script implementing SPEC §5; replace the current lsof-kill script with a container stop/remove that never removes the volume.
- Architecture: TECH_STACK §5 stop_mac.sh bullet; architecture.md Docker & Deployment.
- Interfaces: bash (`set -euo pipefail`), executable; stops and removes the running `finally` container; safe when no container is running; no `docker volume rm` of `finally-data`.
- Depends on: finally/Dockerfile (`fin-916`) container/image name `finally`
- Consumed by: end users (macOS/Linux shutdown).
- Acceptance:
  - `bash -n` passes and repeated execution succeeds idempotently.
  - Removes the container but never deletes the `finally-data` volume (`docker volume rm` absent).
- Verify: `bash -n finally/scripts/stop_mac.sh`

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: Next.js generated TypeScript ambient reference file for the frontend project. Already present and conforming (201 bytes, standard references).
- Architecture: architecture.md Planned file layout (frontend files); copied by `COPY finally/frontend/ ./` in `finally/Dockerfile` Stage 1.
- Interfaces: standard `/// <reference types="next" />` and `/// <reference types="next/image-types/global" />` lines; no custom types.
- Depends on: `<none>`
- Consumed by: phase gate `(cd finally/frontend && npm run build)` and finally/Dockerfile (`fin-916`) Stage 1.
- Acceptance:
  - File present at `finally/frontend/next-env.d.ts` with the standard Next.js references and compiles with the project tsconfig during `npm run build`.
  - No hand-written app logic added here.
- Verify: `(cd finally/frontend && npm install --ignore-scripts && npm run build)`

### fin-p2g: finally/db/.gitkeep
- Scope: Keeps the host volume mount directory `finally/db/` in the repo while `finally.db` is gitignored. Already present and conforming.
- Architecture: TECH_STACK §2 Directory Structure (`db/.gitkeep`); architecture.md phase note `project-foundation-support` owns it.
- Interfaces: placeholder file only; no committed database file in `finally/db/`.
- Depends on: `<none>`
- Consumed by: runtime volume mount `/app/db` (`-v finally-data:/app/db`).
- Acceptance:
  - File exists at `finally/db/.gitkeep`; directory `finally/db/` exists and contains no committed `finally.db`.
- Verify: `test -f finally/db/.gitkeep`

### fin-oip: finally/backend/app/db/schema.sql
- Scope: SQLite DDL for the six SPEC tables (SPEC `database-and-portfolio.md` §2). File already exists on disk and appears complete; kept last since it already provides what later beads consume.
- Architecture: architecture.md database bullet and `project-foundation-support` phase note.
- Interfaces: `CREATE TABLE IF NOT EXISTS` for `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages` with SPEC columns, `user_id` default `'default'`, `cash_balance` default `10000.0`, `UNIQUE(user_id, ticker)` on `watchlist` and `positions`, `trades.side`, `chat_messages.role/content/actions`; index statements allowed.
- Depends on: `<none>`
- Consumed by: finally/backend/app/db/seed.py (`fin-8ho`), finally/backend/tests/test_schema.py (`fin-eg2`), later-phase `connection.py`.
- Acceptance:
  - DDL executes with stdlib `sqlite3` on an empty in-memory database and is idempotent (`IF NOT EXISTS`).
  - All six tables and every SPEC §2 column/default/constraint exist; `watchlist`/`positions` enforce `UNIQUE(user_id, ticker)`.
  - No placeholder/stub SQL.
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

## Future considerations
- Later phases extend `seed.py`/`test_schema.py` as routes and the portfolio engine land; not part of this phase's beads.
- The Playwright harness compose belongs in `finally/test/docker-compose.test.yml` (testing-release); it is out of scope here and must not remain in `finally/docker-compose.yml`.
