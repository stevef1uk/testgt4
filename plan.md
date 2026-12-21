# Implementation plan: project-foundation-support

Active phase: `project-foundation-support`. Scope is the 10 paths in `required_files`. Later-phase paths (routes, market, LLM, UI components, lockfile) get their own beads in their phases.

Execution order: unresolved work first (schema, seed, next-env, .env.example), then the bead gates that depend on them. Dependencies listed below are only edges within this phase or completed prior phases.

## Bead map

### fin-oip: finally/backend/app/db/schema.sql
- Scope: SQLite DDL creating the six tables (profile, positions, trades, snapshots, watchlist, chat_messages) used by the repository layer.
- Architecture: Database and Project Foundation Support sections of architecture.md.
- Interfaces: plain SQL file; no Python exports.
- Depends on: <none>
- Consumed by: fin-8ho (seed.py), fin-eg2 (test_schema.py)
- Acceptance:
  - Executing schema.sql via `sqlite3` into an empty database creates exactly six tables with the names above.
  - Statements are idempotent (CREATE TABLE IF NOT EXISTS).
  - File does not import or reference the connection module delivered later.
- Verify: `cd finally/backend && uv run pytest tests/test_schema.py -q`

### fin-8ho: finally/backend/app/db/seed.py
- Scope: lazy seed of user `default` with cash `10000.0` and the ten default watchlist tickers.
- Architecture: Project Foundation Support section of architecture.md.
- Interfaces: seed routine inserts default rows only; no business rules.
- Depends on: fin-oip (finally/backend/app/db/schema.sql)
- Consumed by: fin-eg2 (test_schema.py)
- Acceptance:
  - Seed inserts profile user `default` with cash 10000.0.
  - Watchlist contains exactly AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
  - Running seed twice leaves row counts unchanged (idempotent).
  - Module does not import the connection module delivered later.
- Verify: `cd finally/backend && uv run pytest tests/test_schema.py -q`

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: schema and seed tests reading schema.sql directly through the standard `sqlite3` module.
- Architecture: Unit tests section (lazy init, tables, seed data).
- Interfaces: test module only.
- Depends on: fin-oip (finally/backend/app/db/schema.sql), fin-8ho (finally/backend/app/db/seed.py)
- Consumed by: <none>
- Acceptance:
  - Test asserts six tables exist after applying schema.sql.
  - Test asserts profile cash equals 10000.0 for user `default`.
  - Test asserts the ten tickers listed above, exactly, in the watchlist.
  - Test asserts re-seeding does not duplicate rows.
  - Test does not import the connection module.
- Verify: `cd finally/backend && uv run pytest tests/test_schema.py -q`

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: generated Next.js type reference file, written by `next build`. Not handwritten.
- Architecture: Project Foundation Support section of architecture.md (tool output of the build).
- Interfaces: none; generated reference file.
- Depends on: finally/frontend/package.json (completed project-foundation output)
- Consumed by: fin-916 (Dockerfile frontend builder copies the frontend directory)
- Acceptance:
  - File exists after `npm run build` in finally/frontend.
  - Content is the Next.js generated header; no UI behaviour or handwritten components are added.
  - No rendered-screen or interaction assertions belong to this bead; the phase gate is the build plus existence check.
- Verify: `cd finally/frontend && npm install --ignore-scripts && npm run build && test -f next-env.d.ts`

### fin-my5: finally/.env.example
- Scope: environment template with the variables read by the app entrypoint: MASSIVE_API_KEY, LLM_MOCK, OPENROUTER_API_KEY, FRONTEND_OUT_DIR.
- Architecture: Repository-level and script files; Docker & Deployment sections of architecture.md.
- Interfaces: key=value template; no code exports.
- Depends on: <none>
- Consumed by: fin-u17 (docker-compose.yml), fin-1uy (start_mac.sh)
- Acceptance:
  - File contains each variable above with an empty or documented default.
  - No real secret values are committed.
- Verify: `test -f finally/.env.example && grep -q MASSIVE_API_KEY finally/.env.example`

### fin-916: finally/Dockerfile
- Scope: two-stage build: node:20-slim frontend builder that copies the frontend directory and runs the static export; python:3.12-slim runtime that runs `uv sync --no-dev` and starts uvicorn app.main:app on port 8010.
- Architecture: Docker & Deployment section of architecture.md (Dockerfile reproduced there).
- Interfaces: none; build file.
- Depends on: fin-xsz (finally/frontend/next-env.d.ts), finally/frontend/package.json (completed project-foundation output)
- Consumed by: fin-u17 (docker-compose.yml)
- Acceptance:
  - Stage 1 copies `finally/frontend/` as a directory, not named component paths.
  - Stage 2 copies the backend manifest and app directory, runs `uv sync --no-dev`.
  - Frontend export is copied to `/app/frontend/out`.
  - `EXPOSE 8010` and the ENTRYPOINT match the architecture verbatim.
  - The Dockerfile gate in this phase is the text check below; the full image build is exercised in testing-release.
- Verify: `test -f finally/Dockerfile && grep -q 'EXPOSE 8010' finally/Dockerfile`

### fin-u17: finally/docker-compose.yml
- Scope: single `app` service built from finally/Dockerfile, port 8010, volume `finally-data` mounted at /app/db, env from `.env`.
- Architecture: Docker & Deployment section of architecture.md.
- Interfaces: none.
- Depends on: fin-916 (finally/Dockerfile), fin-my5 (finally/.env.example), fin-p2g (finally/db/.gitkeep)
- Consumed by: fin-1uy (start_mac.sh), fin-0fd (stop_mac.sh)
- Acceptance:
  - Service `app` builds from `finally/Dockerfile` with repository-root context.
  - Port mapping `8010:8010` and volume `finally-data:/app/db` are present.
- Verify: `test -f finally/docker-compose.yml && grep -q 8010 finally/docker-compose.yml`

### fin-1uy: finally/scripts/start_mac.sh
- Scope: macOS launcher that copies .env.example to .env if absent and runs docker compose up.
- Architecture: Repository-level and script files of architecture.md.
- Interfaces: shell script.
- Depends on: fin-u17 (finally/docker-compose.yml), fin-my5 (finally/.env.example)
- Consumed by: <none>
- Acceptance:
  - Script is executable and passes `bash -n`.
  - Script references docker-compose.yml and port 8010.
- Verify: `bash -n finally/scripts/start_mac.sh`

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: macOS stop script running docker compose down.
- Architecture: Repository-level and script files of architecture.md.
- Interfaces: shell script.
- Depends on: fin-u17 (finally/docker-compose.yml)
- Consumed by: <none>
- Acceptance:
  - Script is executable and passes `bash -n`.
- Verify: `bash -n finally/scripts/stop_mac.sh`

### fin-p2g: finally/db/.gitkeep
- Scope: empty volume placeholder so `finally/db/` exists in git.
- Architecture: Project Foundation Support section of architecture.md.
- Interfaces: none.
- Depends on: <none>
- Consumed by: fin-u17 (docker-compose.yml)
- Acceptance:
  - File exists and is tracked; SQLite database files are not committed.
- Verify: `test -f finally/db/.gitkeep`

## Verification gate

Phase gate (from architecture qa_verify_command): all 10 paths exist, `npm install --ignore-scripts` and `npm run build` succeed in finally/frontend, `next-env.d.ts` exists after build, and `uv run pytest tests/test_schema.py -q` passes in finally/backend.

## Future considerations

- Later phases own routes, market data, portfolio engine, LLM, UI components, and the backend lockfile used by the image build. Their beads are not created here.
