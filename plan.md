# Implementation plan: testing-release (Phase 8)

## Scope

This phase covers exactly the nine `testing-release` required paths. Bead IDs come from `bd list --limit=0 --all` output in this session. No beads are created or deleted for this phase.

Bead status at planning time:
- Open: fin-6n4 (`finally/test/docker-compose.test.yml`), fin-ylu (`finally/test/e2e.spec.ts`)
- In progress: fin-437 (`finally/test/playwright.config.ts`)
- Closed (must still pass the gate): fin-zxx, fin-q4v, fin-l9y, fin-fnl, fin-a45, fin-73f

Closed status does not waive acceptance. Every bead must pass the full phase verification command below.

## Phase verification command (complete)

Every bead's `Verify:` is this single command, run from the rig root:

`test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium --project=chromium-e2e)`

Partial spec runs, `--list` parses, and type checks alone do not satisfy the gate. The Playwright step must include both projects so the mutating golden path runs.

## Isolation requirement

Every spec starts from the $10,000 seed on a fresh DB. Mechanism (all within this phase's files, no reset route):
1. `finally/test/playwright.config.ts` webServer removes `../db/finally.db` once at the start of each run, so the backend re-seeds at startup. `reuseExistingServer` is false under CI.
2. Playwright projects order execution. Project `chromium` runs the read-only specs (`specs/dashboard.spec.ts`). Project `chromium-e2e` declares `dependencies: ['chromium']` and runs `e2e.spec.ts`, the only file that buys and sells. With `workers: 1` and `fullyParallel: false`, all read-only first-load assertions run before any cash mutation.
3. `finally/test/specs/dashboard.spec.ts` must stay read-only: no trades, no watchlist writes.
4. The docker compose harness uses a fresh `finally-data` volume per run and `down -v` at teardown, matching the isolation contract in SPEC.

No per-test reseed is used, because no reset contract exists in architecture.md.

## Queue order

Unresolved work runs first, then closed artifacts. Dependencies use `Depends on:`.

1. fin-437 (in progress), fin-6n4 (open), fin-ylu (open)
2. fin-zxx, fin-q4v, fin-l9y, fin-fnl, fin-a45, fin-73f (closed; re-verified by the gate)

## Bead map

### fin-437: finally/test/playwright.config.ts
- Scope: projects `chromium` (testMatch `specs/**/*.spec.ts`) and `chromium-e2e` (testMatch `e2e.spec.ts`, `dependencies: ['chromium']`); `workers: 1`; `fullyParallel: false`; webServer removes the DB, rebuilds the frontend, and starts uvicorn on port 8010.
- Architecture: testing-and-e2e config section.
- Interfaces: default export from `defineConfig`; `baseURL` from `BASE_URL`, default `http://127.0.0.1:8010`.
- Depends on: none (fixtures are imported by specs, not by config).
- Consumed by: fin-6n4, fin-ylu, fin-73f.
- Acceptance: `retries` is 1 under CI; `reuseExistingServer` is `!process.env.CI`; `webServer.url` is `http://127.0.0.1:8010/api/health`; running `--project=chromium-e2e` runs after the read-only project.
- Verify: full phase verification command.

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: `app` service built from `finally/Dockerfile`; `playwright` service reaches `app` over the internal network; named volume `finally-data`.
- Architecture: testing-and-e2e harness section; Phase 8 deliverable.
- Interfaces: service `app` on port 8010; env `PORT`, `LLM_MOCK`, `START_MARKET_TASK`; healthcheck via Python `urllib` against `/api/health`.
- Depends on: `finally/Dockerfile`, `finally/test/playwright.config.ts` (fin-437).
- Consumed by: fin-ylu.
- Acceptance: `app` reaches healthy; the `playwright` command runs both `--project=chromium --project=chromium-e2e`; `down -v` removes the volume so each run starts from the seed.
- Verify: full phase verification command, plus `docker compose -f finally/test/docker-compose.test.yml config` validates.

### fin-zxx: finally/planning/PLAN.md
- Scope: this planning document, kept consistent with the Bead map above.
- Architecture: planning artifact for the active phase.
- Depends on: none.
- Acceptance: lists every testing-release `required_files` path exactly once, each with a real bead ID from `bd list --limit=0`.
- Verify: full phase verification command.

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: `DashboardPage` with `goto`, `expectLoaded`, and locators for heading, cash, and connection indicator; exports `DEFAULT_TICKERS` (ten symbols).
- Architecture: Page Objects section.
- Depends on: none.
- Consumed by: fin-l9y, fin-73f, fin-ylu.
- Acceptance: `expectLoaded` asserts the FinAlly heading, `$10,000` cash, a connection indicator, and all ten default tickers.
- Verify: full phase verification command.

### fin-l9y: finally/test/fixtures/base.ts
- Scope: extends Playwright `test` with a `dashboard` fixture that navigates to `/` and waits for the SSE connection.
- Architecture: shared fixtures section.
- Depends on: fin-q4v.
- Consumed by: fin-73f, fin-ylu.
- Acceptance: waits up to 15s for a connected or live indicator before handing the page to the test.
- Verify: full phase verification command.

### fin-fnl: finally/test/api/helpers.ts
- Scope: REST helpers for `GET /api/portfolio` and `GET /api/watchlist`, plus trade and snapshot reads used by the golden path.
- Architecture: API helpers section.
- Depends on: none.
- Consumed by: fin-ylu.
- Acceptance: each helper returns parsed JSON and throws on non-2xx responses.
- Verify: full phase verification command.

### fin-a45: finally/backend/tests/test_api.py
- Scope: pytest coverage of the HTTP surface: health, portfolio, watchlist, and trade routes.
- Architecture: backend test section.
- Depends on: backend routes from earlier phases.
- Acceptance: `LLM_MOCK=true uv run pytest -q` passes.
- Verify: full phase verification command.

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level golden path, run in project `chromium-e2e` after the read-only project, against the fresh DB. This is the only file in the phase that mutates cash.
- Architecture: e2e spec section.
- Depends on: fin-437 (projects), fin-l9y, fin-fnl, fin-q4v.
- Acceptance:
  - Load the dashboard via the `dashboard` fixture; verify `/api/health` and the seeded $10,000 state.
  - Buy shares of a default ticker through the trading panel; verify the position appears in the positions table and the heatmap, and that cash decreases.
  - Sell some or all of that position; verify the position is reduced or removed, cash rises by the proceeds, and the heatmap updates.
  - Verify the P&L snapshot advances after the trades (latest total differs from the value read before the buy).
- Verify: full phase verification command.

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: first-load dashboard assertions and the `/api/health` response. Read-only.
- Architecture: dashboard spec section.
- Depends on: fin-q4v, fin-l9y, fin-437 (runs in project `chromium`).
- Acceptance: the first-load test asserts heading, `$10,000` cash, connection indicator, and ten tickers with rendered text; the health test expects status 200 with `status: ok`. No trades or watchlist writes.
- Verify: full phase verification command.

## Future considerations

Items outside Phase 8 belong to their own phases and are not added to any bead here.
