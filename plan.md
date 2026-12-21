# Implementation plan: project-foundation-support

Active phase: project-foundation-support. This plan covers only the 10 paths in required_files for this phase. Later phases get their own beads and sections.

Order: unresolved work first (fin-8ho is in progress, fin-oip and fin-my5 and fin-xsz are open), then closed beads whose files are already on disk.

## Bead map

### fin-oip: finally/backend/app/db/schema.sql
- Scope: SQLite DDL for the portfolio, watchlist, and trade tables defined in SPEC database-and-portfolio.
- Architecture: finally/backend/app/db/schema.sql (see architecture.md database section).
- Interfaces: DDL only; no exported symbols.
- Depends on: <none>
- Consumed by: finally/backend/app/db/seed.py, finally/backend/tests/test_schema.py
- Acceptance: every table named in SPEC is created exactly once with the columns and constraints from architecture.md.
- Acceptance: schema applies cleanly to an empty SQLite database with no errors.
- Acceptance: re-applying the schema is idempotent (CREATE ... IF NOT EXISTS).
- Verify: cd finally/backend && uv run pytest tests/test_schema.py -q

### fin-8ho: finally/backend/app/db/seed.py
- Scope: seed the default watchlist and starting cash balance defined in SPEC.
- Architecture: finally/backend/app/db/seed.py (see architecture.md database section).
- Interfaces: a seed entry point callable after schema creation.
- Depends on: finally/backend/app/db/schema.sql
- Consumed by: finally/backend/tests/test_schema.py
- Acceptance: seeding an empty database inserts the default watchlist tickers and starting cash from SPEC.
- Acceptance: seeding twice does not duplicate rows.
- Verify: cd finally/backend && uv run pytest tests/test_schema.py -q

### fin-eg2: finally/backend/tests/test_schema.py
- Scope: tests that prove schema creation and seed behaviour.
- Architecture: finally/backend/tests/test_schema.py (see architecture.md testing section).
- Interfaces: pytest test functions only.
- Depends on: finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py
- Consumed by: <none>
- Acceptance: a test proves each SPEC table exists after schema application.
- Acceptance: a test proves seed rows match SPEC defaults and are not duplicated on re-run.
- Verify: cd finally/backend && uv run pytest tests/test_schema.py -q

### fin-xsz: finally/frontend/next-env.d.ts
- Scope: Next.js type reference file generated for the frontend build.
- Architecture: finally/frontend/next-env.d.ts (see architecture.md frontend section).
- Interfaces: type reference directives only.
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists and contains the standard Next.js reference directives.
- Verify: cd finally/frontend && npm run build && test -f next-env.d.ts

### fin-my5: finally/.env.example
- Scope: example environment file listing every variable the app reads, with no real secrets.
- Architecture: finally/.env.example (see architecture.md configuration section).
- Interfaces: environment variable names only.
- Depends on: <none>
- Consumed by: finally/scripts/start_mac.sh, finally/docker-compose.yml
- Acceptance: every variable required by SPEC appears with a placeholder value.
- Acceptance: no real API keys or secrets are present.
- Verify: test -f finally/.env.example

### fin-916: finally/Dockerfile
- Scope: container image for the backend and built frontend.
- Architecture: finally/Dockerfile (see architecture.md deployment section).
- Interfaces: container build only.
- Depends on: finally/backend/pyproject.toml, finally/frontend/package.json
- Consumed by: finally/docker-compose.yml
- Acceptance: image builds from the repository root with no manual steps.
- Acceptance: container starts the app on the port documented in SPEC.
- Verify: docker build -f finally/Dockerfile -t fin-app finally

### fin-u17: finally/docker-compose.yml
- Scope: compose file that runs the app image with the env file from finally/.env.example.
- Architecture: finally/docker-compose.yml (see architecture.md deployment section).
- Interfaces: compose service definitions only.
- Depends on: finally/Dockerfile, finally/.env.example
- Consumed by: finally/scripts/start_mac.sh, finally/scripts/stop_mac.sh
- Acceptance: compose config validates and the app service builds from finally/Dockerfile.
- Verify: docker compose -f finally/docker-compose.yml config

### fin-1uy: finally/scripts/start_mac.sh
- Scope: start script that brings up the compose stack on macOS.
- Architecture: finally/scripts/start_mac.sh (see architecture.md scripts section).
- Interfaces: shell entry point, no arguments required.
- Depends on: finally/docker-compose.yml, finally/.env.example
- Consumed by: <none>
- Acceptance: script exits non-zero when Docker is unavailable and zero when the stack starts.
- Verify: bash -n finally/scripts/start_mac.sh

### fin-0fd: finally/scripts/stop_mac.sh
- Scope: stop script that tears down the compose stack on macOS.
- Architecture: finally/scripts/stop_mac.sh (see architecture.md scripts section).
- Interfaces: shell entry point, no arguments required.
- Depends on: finally/docker-compose.yml
- Consumed by: <none>
- Acceptance: stopping a running stack removes its containers and exits zero.
- Verify: bash -n finally/scripts/stop_mac.sh

### fin-p2g: finally/db/.gitkeep
- Scope: placeholder that keeps the finally/db directory tracked in git.
- Architecture: finally/db/.gitkeep (see architecture.md repository layout).
- Interfaces: none.
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists in the repository and is empty or contains only a comment.
- Verify: test -f finally/db/.gitkeep

## Future considerations
- Market data, portfolio engine, LLM, and frontend components belong to later phases and are not in this bead map.
