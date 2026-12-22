# Implementation plan — testing-release (Phase 8)

## Scope and rework

This phase covers the nine `testing-release` required paths. Bead IDs below come from `bd list --limit=0 ` output in this session. fin-6n4 is OPEN and is the first item in the queue. The other eight beads are CLOSED from earlier attempts and are listed so their paths and dependency edges stay visible. Closed status does not waive their acceptance: each must still pass once the shared gate runs.

QA reported that the full Chromium gate is red. Specs that run before others leave the shared SQLite database depleted (for example, `Insufficient cash ... balance is 19.12` in trading specs), because the webServer seeds the DB only once per run. That isolation defect is in scope for this phase. It is resolved by changing the owned files below, not by deferring it. No new beads are created for it.

Isolation requirement (owned by fin-437 and fin-l9y together):
- Every spec file starts from the $10,000 seed. The polecat chooses one mechanism that matches architecture.md and SPEC testing section: a per-run fresh DB path configured in `finally/test/playwright.config.ts`, or a fixture in `finally/test/fixtures/base.ts` that re-seeds state before each test.
- The mechanism must not change `finally/test/specs/*` files outside this phase's required paths.
- Verification is the full gate command below, run from a clean DB. A passing single spec alone is not sufficient.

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
- Scope: Chromium project, `testMatch` covering `e2e.spec.ts` and `specs/**/*.spec.ts`, webServer that rebuilds the frontend and starts uvicorn on port 8010. Owns the per-run DB reset path used by the isolation requirement.
- Architecture: testing-and-e2e config section.
- Interfaces: default export from `defineConfig`; `baseURL` from `BASE_URL`.
- Depends on: `finally/test/fixtures/base.ts` (fin-l9y).
- Consumed by: fin-6n4.
- Acceptance: `workers: 1`; `reuseExistingServer` is false under CI; `webServer.url` is `/api/health`; the DB starts from the seed for the full run.
- Verify: `cd finally/test && npx playwright test --list` parses the config; the full gate is the phase proof.

### fin-zxx: finally/planning/PLAN.md
- Scope: this planning document, kept consistent with the Bead map above.
- Architecture: planning artifact for the active phase.
- Acceptance: lists every testing-release `required_files` path exactly once, each with a real bead ID from `bd list`.
- Verify: `test -f finally/planning/PLAN.md`.

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: `DashboardPage` page object with `goto`, `expectLoaded`, and locators for heading, cash, and connection indicator.
- Architecture: Page Objects section; `DEFAULT_TICKERS` (ten symbols).
- Depends on: none.
- Consumed by: fin-l9y, fin-73f.
- Acceptance: `expectLoaded` asserts the FinAlly heading, `$10,000` cash, a connection indicator, and all ten default tickers.
- Verify: `cd finally/test && npx tsc --noEmit`.

### fin-l9y: finally/test/fixtures/base.ts
- Scope: extends the Playwright `test` with a `dashboard` fixture that navigates to `/` and waits for the SSE connection. Owns the per-test re-seed if the isolation mechanism uses fixtures.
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

## Verification gate

The phase is complete only when this full command passes from a clean DB:

`(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

Partial spec runs do not satisfy the gate.
