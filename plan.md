# Implementation plan — testing-release (Phase 8)

## Rework note (QA plan review)

QA reported that the shared verification gate is red. The three failing Chromium specs are `specs/trading.spec.ts:21`, `:34`, and `:49`. They fail with `Insufficient cash ... balance is 19.12` because earlier specs leave the shared SQLite DB depleted, and the webServer resets it only once per run. The harness fix (per-test state isolation or a per-spec reset) is outside the closed scope of fin-6n4 and is deferred to QA/test rework. Bead order below puts unresolved debt first: `fin-6n4` is still open, so it leads the queue. The other eight beads are already closed; they are listed so their exact paths and dependency edges stay visible to QA.

## Bead map

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: multi-service compose harness. The `app` service runs the built image; the `playwright` service reaches it over the internal network. Healthcheck uses Python `urllib`, not curl.
- Architecture: testing-and-e2e harness section; Phase 8 deliverable `docker-compose.test.yml`.
- Interfaces: service `app` on port 8010, env `PORT`, `LLM_MOCK`, `START_MARKET_TASK`; named volume `finally-data`.
- Depends on: `finally/Dockerfile`, `finally/test/playwright.config.ts` (fin-437).
- Consumed by: fin-ylu (`finally/test/e2e.spec.ts`), fin-73f (`finally/test/specs/dashboard.spec.ts`).
- Acceptance: `docker compose -f test/docker-compose.test.yml up` brings `app` to healthy; the `playwright` service runs `npx playwright test --project=chromium`; `down -v` removes the volume so each run starts from the $10,000 seed.
- Verify: `docker compose -f finally/test/docker-compose.test.yml config` validates; full run of the phase gate.

### fin-437: finally/test/playwright.config.ts
- Scope: Chromium project, `testMatch` covering `e2e.spec.ts` and `specs/**/*.spec.ts`, webServer that rebuilds the frontend and starts uvicorn on port 8010.
- Architecture: testing-and-e2e config section.
- Interfaces: default export from `defineConfig`; `baseURL` from `BASE_URL`.
- Depends on: `finally/test/fixtures/base.ts` (fin-l9y).
- Consumed by: fin-6n4.
- Acceptance: `workers: 1`; `reuseExistingServer` is false under CI; `webServer.url` is `/api/health`.
- Verify: `cd finally/test && npx playwright test --list` parses the config (listing only; the full run is the phase gate).

### fin-zxx: finally/planning/PLAN.md
- Scope: this planning document, kept consistent with the Bead map above.
- Architecture: planning artifact for the active phase.
- Acceptance: lists every testing-release `required_files` path exactly once, each with a real bead ID.
- Verify: `test -f finally/planning/PLAN.md`.

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: `DashboardPage` page object with `goto`, `expectLoaded`, and locators for heading, cash, and connection indicator.
- Architecture: Page Objects section; `DEFAULT_TICKERS` (ten symbols).
- Depends on: none.
- Consumed by: fin-l9y, fin-73f.
- Acceptance: `expectLoaded` asserts the FinAlly heading, `$10,000` cash, a connection indicator, and all ten default tickers.
- Verify: `cd finally/test && npx tsc --noEmit`.

### fin-l9y: finally/test/fixtures/base.ts
- Scope: extends the Playwright `test` with a `dashboard` fixture that navigates to `/` and waits for the SSE connection.
- Architecture: shared fixtures section.
- Depends on: fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: fin-437, fin-73f, fin-ylu.
- Acceptance: the fixture waits up to 15s for a connected or live indicator before handing the page to the test.
- Verify: `cd finally/test && npx tsc --noEmit`.

### fin-fnl: finally/test/api/helpers.ts
- Scope: REST helpers used by specs to read `GET /api/portfolio` and `GET /api/watchlist`, and to compare positions and cash.
- Architecture: API helpers section.
- Depends on: none.
- Consumed by: fin-ylu, fin-73f, and the trading specs.
- Acceptance: each helper returns parsed JSON and fails on non-2xx responses.
- Verify: `cd finally/test && npx tsc --noEmit`.

### fin-a45: finally/backend/tests/test_api.py
- Scope: pytest coverage of the HTTP surface: health, portfolio, watchlist, and trade routes.
- Architecture: backend test section.
- Depends on: backend routes from earlier phases.
- Acceptance: `LLM_MOCK=true uv run pytest -q` passes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q`.

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level end-to-end smoke flow: load the dashboard, verify health, and verify the seeded state.
- Architecture: e2e spec section.
- Depends on: fin-l9y, fin-fnl.
- Acceptance: the spec uses the shared `dashboard` fixture and passes against a fresh DB.
- Verify: `cd finally/test && npx playwright test e2e.spec.ts --project=chromium`.

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: first-load dashboard assertions and the `/api/health` response.
- Architecture: dashboard spec section.
- Depends on: fin-q4v, fin-l9y.
- Acceptance: the first-load test asserts the heading, cash, connection indicator, and ten tickers; the health test expects status 200 with `status: ok`.
- Verify: `cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium`.

## Deferred (not this phase)

- `finally/test/specs/trading.spec.ts` (buy, sell, insufficient cash, oversell) is referenced by QA but is not in this phase's `required_files`. Its shared-DB isolation fix is deferred to QA/test rework.
- Frontend component and backend route beads from earlier phases are already closed and are not re-planned here.

## Verification gate

`(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`
