# Implementation plan — testing-release

## Scope

Active phase `testing-release` covers the Playwright end-to-end harness, its
page objects and fixtures, the API test helpers, the backend API test module,
the docker compose test harness, and this planning artifact. The open
implementation failure is the Playwright-managed backend on 127.0.0.1:8010
dying mid-run: 34 of 35 Chromium tests fail with ERR_CONNECTION_REFUSED after
the first test. The unresolved webServer lifecycle is therefore ordered first;
green artifacts follow.

## Active-phase verification gate

The phase is complete only when this full gate passes from the rig root:

test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

Per-bead Verify lines are necessary but not sufficient; the full backend pytest
run and the full Chromium Playwright run are the phase acceptance.

## Bead map

### fin-437: finally/test/playwright.config.ts
- Scope: Owns the `webServer` lifecycle for the Chromium run. Keeps the FastAPI
  backend on 127.0.0.1:8010 alive for the whole run.
- Architecture: testing-and-e2e.md, Playwright configuration section.
- Interfaces: default export `defineConfig`; `webServer.url` is
  `http://127.0.0.1:8010/api/health`; `workers: 1`; project `chromium`.
- Depends on: <none>
- Consumed by: fin-l9y (finally/test/fixtures/base.ts), fin-ylu (finally/test/e2e.spec.ts), fin-73f (finally/test/specs/dashboard.spec.ts)
- Acceptance:
  - After the first test completes, the backend still answers `GET /api/health` with 200 for the remaining tests; no ERR_CONNECTION_REFUSED.
  - The webServer command's stdout and stderr are captured so a mid-run exit is diagnosable.
  - If the webServer exits or port 8010 is held by a stale process, the run fails fast with a clear message.
  - `reuseExistingServer` is false when `CI` is set.
  - `BASE_URL` defaults to `http://127.0.0.1:8010` and is honored by every spec.
- Verify: `cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium` passes all 35 tests with no connection-refused errors.

### fin-zxx: finally/planning/PLAN.md
- Scope: This planning artifact. Records phase scope, acceptance, and the verification gate.
- Architecture: delivery-phases.md, testing-release phase.
- Interfaces: none (documentation artifact).
- Depends on: <none>
- Consumed by: planner validation in later phases.
- Acceptance:
  - Lists every required file for the testing-release phase.
  - Its verification section matches the active-phase gate above exactly.
- Verify: `test -f finally/planning/PLAN.md`

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: Compose harness running the app service and the Playwright service on the internal network.
- Architecture: testing-and-e2e.md, docker compose test section.
- Interfaces: service `app` (port 8010, healthcheck on `/api/health`); service `playwright` (BASE_URL `http://app:8010`).
- Depends on: <none>
- Consumed by: finally/docker-compose.yml harness runs.
- Acceptance:
  - The playwright service starts only after app reports healthy.
  - BASE_URL resolves to `http://app:8010` inside the compose network.
- Verify: `test -f finally/test/docker-compose.test.yml`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page object for the dashboard SPA at "/". Role-based locators only.
- Architecture: testing-and-e2e.md, page objects section.
- Interfaces: class `DashboardPage` with `goto()` and `expectLoaded()`.
- Depends on: <none>
- Consumed by: fin-l9y (finally/test/fixtures/base.ts)
- Acceptance:
  - `goto()` navigates to "/".
  - `expectLoaded()` asserts the main heading is visible.
- Verify: `test -f finally/test/pages/dashboard.page.ts`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared Playwright fixtures; provides a `dashboard` fixture already navigated to "/".
- Architecture: testing-and-e2e.md, fixtures section.
- Interfaces: exports `test` (extends base with `dashboard`) and `expect`.
- Depends on: fin-q4v (finally/test/pages/dashboard.page.ts)
- Consumed by: fin-73f (finally/test/specs/dashboard.spec.ts), fin-ylu (finally/test/e2e.spec.ts)
- Acceptance:
  - The `dashboard` fixture is a DashboardPage navigated to "/" before the test body runs.
- Verify: `test -f finally/test/fixtures/base.ts`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for `/api/health`, `/api/portfolio`, `/api/watchlist`.
- Architecture: api-contracts.md, endpoint shapes.
- Interfaces: `getHealth`, `getPortfolio`, `getWatchlist` taking an `APIRequestContext`.
- Depends on: <none>
- Consumed by: fin-73f (finally/test/specs/dashboard.spec.ts), fin-ylu (finally/test/e2e.spec.ts)
- Acceptance:
  - `getHealth` returns the HTTP status code.
  - `getPortfolio` and `getWatchlist` return the parsed JSON body.
- Verify: `test -f finally/test/api/helpers.ts`

### fin-a45: finally/backend/tests/test_api.py
- Scope: Backend API test module covering health, portfolio, and watchlist endpoints with LLM mocked.
- Architecture: testing-and-e2e.md, backend API tests section.
- Interfaces: pytest test functions against the FastAPI app; no new production symbols.
- Depends on: <none>
- Consumed by: backend verification gate `(cd finally/backend && LLM_MOCK=true uv run pytest -q)`.
- Acceptance:
  - Health endpoint returns 200 with `status: ok`.
  - Portfolio and watchlist endpoints return the SPEC-defined default shapes.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest -q)`

### fin-ylu: finally/test/e2e.spec.ts
- Scope: End-to-end spec covering the trading and watchlist user flows on the dashboard.
- Architecture: testing-and-e2e.md, e2e flows section.
- Interfaces: Playwright test file importing `test`, `expect` from fixtures and helpers.
- Depends on: fin-l9y (finally/test/fixtures/base.ts), fin-fnl (finally/test/api/helpers.ts), fin-437 (finally/test/playwright.config.ts)
- Consumed by: Chromium gate `npx playwright test --project=chromium`.
- Acceptance:
  - Covers the default watchlist and portfolio render flows from SPEC.
  - Does not depend on tests that run before it (fullyParallel false, workers 1 still isolated by fixtures).
- Verify: `cd finally/test && npx playwright test --project=chromium e2e.spec.ts`

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard smoke spec: SPA loads at "/" and `/api/health` reports ok.
- Architecture: testing-and-e2e.md, dashboard smoke section.
- Interfaces: Playwright spec using `dashboard` fixture and `request`.
- Depends on: fin-l9y (finally/test/fixtures/base.ts), fin-q4v (finally/test/pages/dashboard.page.ts), fin-fnl (finally/test/api/helpers.ts)
- Consumed by: Chromium gate `npx playwright test --project=chromium`.
- Acceptance:
  - The dashboard heading is visible after load.
  - `GET /api/health` returns 200 with `status: ok`.
- Verify: `cd finally/test && npx playwright test --project=chromium specs/dashboard.spec.ts`

## Future considerations

- Additional spec files (portfolio, trading, watchlist, navigation) belong to later phases and are not in this plan.
