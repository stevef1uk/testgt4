# Implementation plan

Active phase: `project-foundation-support`. This plan covers only the 10 required paths for this phase. Later phases get their own beads and are out of scope here.

## Bead map

Execution order: unresolved work first (open and in-progress beads), then already-closed beads. The schema is first because seed and tests depend on it.

### fin-oip: finally/backend/app/db/schema.sql
- Scope: SQLite DDL file defining the six FinAlly tables. No Python in this file.
- Architecture: architecture.md "Database" and SPEC.md section 2 (database schema).
- Interfaces: `CREATE TABLE` statements for `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`.
- Depends on: <none>
- Consumed by: finally/backend/app/db/seed.py, finally/backend/tests/test_schema.py
- Acceptance:
  - Defines exactly six tables with the names above; no extra tables.
  - `users_profile` has `id` TEXT PRIMARY KEY default `"default"`, `cash_balance` REAL default `10000.0`, `created_at` TEXT.
  - `watchlist` and `positions` each declare `UNIQUE(user_id, ticker)`.
  - `trades` is append-only: columns `id`, `user_id`, `ticker`, `side`, `quantity`, `price`, `executed_at`.
  - `portfolio_snapshots` has `total_value` REAL and `recorded_at` TEXT.
  - `chat_messages` has `role`, `content`, `actions` (nullable JSON text), `created_at`.
  - Every table with `user_id` defaults it to `"default"`.
  - The file applies cleanly to an empty SQLite database with the standard `sqlite3` module (no syntax errors).
- Verify: `test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/frontend/postcss.config.mjs && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-8ho: finally/backend/app/db/seed.py
- Scope: Lazy seed helper that inserts the default profile and watchlist when they are missing. Must not import `finally/backend/app/db/connection.py`, which is delivered later by database-portfolio-engine.
- Architecture: architecture.md "Database" and SPEC.md section 3 (default seed data).
- Interfaces: a seed function that accepts a sqlite3 connection or database path and applies the seed; uses only the standard library `sqlite3`.
- Depends on: finally/backend/app/db/schema.sql (tables must exist before inserts)
- Consumed by: finally/backend/tests/test_schema.py
- Acceptance:
  - Inserts one `users_profile` row with `id="default"` and `cash_balance=10000.0`.
  - Inserts exactly ten `watchlist` rows for user `default`: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
  - Running the seed twice leaves exactly one profile row and exactly ten watchlist rows (idempotent, no duplicates).
  - Does not import `app.db.connection` or any module that does.
  - Creates no positions, trades, snapshots, or chat messages.
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: Tests that read `finally/backend/app/db/schema.sql` directly through the standard `sqlite3` module. Must not import `finally/backend/app/db/connection.py` (delivered later by database-portfolio-engine).
- Architecture: architecture.md "Database" and SPEC.md sections 2 and 3.
- Interfaces: test functions only; no exported symbols.
- Depends on: finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py
- Consumed by: none
- Acceptance:
  - Applies `schema.sql` to an in-memory or temp SQLite database and asserts exactly the six tables exist: `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`.
  - Asserts the default user `default` has `cash_balance` 10000.0 after seeding.
  - Asserts exactly ten watchlist rows for user `default` with tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
  - Asserts re-running the seed does not duplicate profile or watchlist rows.
  - Asserts `UNIQUE(user_id, ticker)` rejects a duplicate watchlist row.
  - Contains no trivial always-pass tests (no `assert True`, no import-only tests).
  - Does not import `app.db.connection`.
- Verify: `(cd finally/backend && uv run pytest tests/test_schema.py -q)`

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: Next.js TypeScript ambient reference file (type references only). This bead covers the file's existence and correctness for the build. It does not define any UI behavior.
- Architecture: architecture.md "Frontend styling and assets" and the frontend build gate.
- Interfaces: a `/// <reference types="next" />` style declaration file with no runtime code.
- Depends on: finally/frontend/package.json (provides the `next` package for type references)
- Consumed by: finally/frontend/tsconfig.json build and `npm run build`
- Acceptance:
  - File exists at `finally/frontend/next-env.d.ts` and contains only Next.js type references.
  - `npm run build` in `finally/frontend` does not fail because of this file.
  - Does not add or require UI interaction, rendered-screen checks, or components. Those belong to later phases (watchlist-market-ui, application-polish, testing-release).
- Verify: `(cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

### fin-uc2: finally/frontend/postcss.config.mjs
- Scope: PostCSS config registering the Tailwind PostCSS plugin so `npm run build` compiles Tailwind utilities.
- Architecture: architecture.md "Frontend styling and assets" (Tailwind v4 PostCSS wiring).
- Interfaces: default export of a PostCSS config object with the Tailwind plugin key.
- Depends on: finally/frontend/package.json (declares tailwindcss and @tailwindcss/postcss as dev dependencies)
- Consumed by: finally/frontend/app/globals.css (Tailwind import compiled through this config)
- Acceptance:
  - File exists at `finally/frontend/postcss.config.mjs`.
  - Registers the Tailwind PostCSS plugin and nothing else.
  - `npm run build` in `finally/frontend` succeeds with this file present.
- Verify: `(cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

### fin-p2g: finally/db/.gitkeep
- Scope: Empty placeholder so the host volume directory `finally/db/` exists in git.
- Architecture: architecture.md "Repository-level and script files" and the Docker volume `finally-data`.
- Interfaces: none (empty file).
- Depends on: <none>
- Consumed by: finally/docker-compose.yml (volume mount target)
- Acceptance:
  - File exists at `finally/db/.gitkeep` and is empty.
  - No database file is committed here; `finally/db/finally.db` is created at runtime.
- Verify: `test -f finally/db/.gitkeep`

### fin-1uy: finally/scripts/start_mac.sh
- Scope: macOS start script that builds and runs the container per architecture.md Docker section.
- Architecture: architecture.md "Repository-level and script files" and "Docker & Deployment".
- Interfaces: shell entry point, no exported symbols.
- Depends on: finally/Dockerfile, finally/docker-compose.yml
- Consumed by: finally/scripts/stop_mac.sh (paired lifecycle)
- Acceptance:
  - File exists at `finally/scripts/start_mac.sh` and is valid bash (`bash -n` passes).
  - Starts the application via the compose file in `finally/`.
- Verify: `bash -n finally/scripts/start_mac.sh`

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: macOS stop script that stops the compose services started by start_mac.sh.
- Architecture: architecture.md "Repository-level and script files".
- Interfaces: shell entry point, no exported symbols.
- Depends on: finally/scripts/start_mac.sh
- Consumed by: none
- Acceptance:
  - File exists at `finally/scripts/stop_mac.sh` and is valid bash (`bash -n` passes).
- Verify: `bash -n finally/scripts/stop_mac.sh`

### fin-916: finally/Dockerfile
- Scope: Two-stage Dockerfile exactly as in architecture.md "Docker & Deployment".
- Architecture: architecture.md "Docker & Deployment" (node:20-slim builder, python:3.12-slim runtime, ENTRYPOINT uvicorn).
- Interfaces: ENTRYPOINT `uvicorn app.main:app --host 0.0.0.0 --port 8010`.
- Depends on: finally/backend/pyproject.toml (project-foundation), finally/frontend/ (directory copy), finally/backend/app/ (project-foundation and earlier in this phase)
- Consumed by: finally/docker-compose.yml, finally/scripts/start_mac.sh
- Acceptance:
  - Stage 1 copies `finally/frontend/` as a directory and runs `npm install --ignore-scripts && npm run build`.
  - Stage 2 copies only the pyproject manifest, the lockfile generated by `uv sync` in project-foundation, and the `finally/backend/app/` package.
  - Exposes port 8010 and sets the venv bin on PATH.
- Verify: `cd finally && docker build -f Dockerfile .`

### fin-u17: finally/docker-compose.yml
- Scope: Compose file that builds the image, publishes 8010, and mounts the `finally-data` volume at `/app/db`.
- Architecture: architecture.md "Docker & Deployment".
- Interfaces: service definition with `ports: 8010:8010` and the data volume.
- Depends on: finally/Dockerfile, finally/db/.gitkeep
- Consumed by: finally/scripts/start_mac.sh, finally/scripts/stop_mac.sh
- Acceptance:
  - Valid compose YAML that `docker compose config` accepts.
  - Publishes port 8010 and mounts the data volume.
- Verify: `cd finally && docker compose -f docker-compose.yml config`

## Phase context

Active delivery phase `project-foundation-support` only. The phase verification gate is:

`test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/frontend/postcss.config.mjs && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)`

Integration contract: not required for this phase, because no server entrypoint file is among the required paths.

## Future considerations

- Connection helpers (`get_connection`, `init_db`) belong to database-portfolio-engine. Until then, schema and seed tests use the standard library `sqlite3` directly.
- Component tests, page objects, and interactive UI checks belong to watchlist-market-ui and later phases.
