# Implementation plan — testing-release

## Scope

Active phase `testing-release` covers the Playwright end-to-end harness, its
page objects and fixtures, the API test helpers, the backend API test module,
the docker compose test harness, and the planning artifact. The open
implementation failure is the Playwright-managed backend on 127.0.0.1:8010
dying mid-run: 34 of 35 Chromium tests fail with ERR_CONNECTION_REFUSED after
the first test. Work is ordered so the unresolved webServer lifecycle is fixed
first and the green artifacts follow.

## Bead map

### fin-437: finally/test/playwright.config.ts
- Scope: Owns the `webServer` lifecycle for the Chromium run. Must keep the
  FastAPI backend on 127.0.0.1:8010 alive for the whole run.
- Architecture: testing-and-e2e.md, Playwright configuration section.
- Interfaces: default export `defineConfig` with `webServer.url` set to
  `http://127.0.0.1:8010/api/health`, `workers: 1`, project `chromium`.
- Depends on: <none>
- Consumed by: fin-l9y (finally/test/fixtures/base.ts), fin-ylu (finally/test/e2e.spec.ts), fin-73f (finally/test/specs/dashboard.spec.ts)
- Acceptance:
  - When the first test completes, the backend still answers `GET /api/health` with 200 for the remaining 34 tests; no ERR_CONNECTION_REFUSED.
  - The webServer command is diagnosed before re-closing: stdout and stderr of the uvicorn process are captured, and the port 8010 state during the run is recorded.
  - If the webServer exits or the port is held by a stale process, the config fails fast with a clear message instead of a silent mid-run loss.
  - `reuseExistingServer` is false when `CI` is set, so CI always starts a fresh server.
  - `BASE_URL` defaults to `http://127.0.0.1:8010` and is honored by every spec.
- Verify: `cd finally/test && npx playwright test --project=chromium` passes all 35 tests with no connection-refused errors.

### fin-zxx: finally/planning/PLAN.md
- Scope: This planning artifact. It records the phase scope, acceptance, and verification gate.
- Architecture: delivery-phases.md, testing-release phase.
- Interfaces: none (documentation artifact).
- Depends on: <none>
- Consumed by: planner validation in later phases.
- Acceptance:
  - Lists every required file for the testing-release phase.
  - Its verification line matches the active-phase gate exactly.
- Verify: `test -f finally/planning/PLAN.md`

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: Compose harness that runs the app service and the Playwright service on the internal network.
- Architecture: testing-and-e2e.md, docker compose test section.
- Interfaces: services `app` (port 8010, healthcheck on `/api/health`) and `playwright` (BASE_URL `http://app:8010`).
- Depends on: <none>
- Consumed by: finally/docker-compose.yml harness runs.
- Acceptance:
  - The playwright service starts only after app reports healthy.
  - BASE_URL resolves to `http://app:8010` inside the compose network.
- Verify: `docker compose -f finally/test/docker-compose.test.yml config -q`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page object for the dashboard at "/".
- Architecture: testing-and-e2e.md, page object section.
- Interfaces: class `DashboardPage` with `goto()` and `expectLoaded()`.
- Depends on: <none>
- Consumed by: fin-l9y (finally/test/fixtures/base.ts)
- Acceptance:
  - `goto()` navigates to "/".
  - `expectLoaded()` asserts the first heading is visible.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared Playwright fixture that supplies a navigated `dashboard`.
- Architecture: testing-and-e2e.md, fixtures section.
- Interfaces: exported `test` extending base with `dashboard: DashboardPage`, and `expect`.
- Depends on: fin-q4v (finally/test/pages/dashboard.page.ts)
- Consumed by: fin-ylu (finally/test/e2e.spec.ts), fin-73f (finally/test/specs/dashboard.spec.ts)
- Acceptance:
  - The `dashboard` fixture is already navigated to "/" when a test receives it.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for health, portfolio, and watchlist endpoints.
- Architecture: api-contracts.md, endpoint shapes.
- Interfaces: `getHealth`, `getPortfolio`, `getWatchlist` taking an `APIRequestContext`.
- Depends on: <none>
- Consumed by: fin-ylu (finally/test/e2e.spec.ts)
- Acceptance:
  - `getHealth` returns the HTTP status code as a number.
  - `getPortfolio` and `getWatchlist` return parsed JSON.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-a45: finally/backend/tests/test_api.py
- Scope: Backend API tests run with LLM_MOCK enabled.
- Architecture: testing-and-e2e.md, backend test section.
- Interfaces: pytest test functions against the FastAPI app.
- Depends on: <none>
- Consumed by: the backend pytest gate.
- Acceptance:
  - Health, portfolio, and watchlist routes return the documented status codes and shapes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q tests/test_api.py`

### fin-ylu: finally/test/e2e.spec.ts
- Scope: End-to-end user journey across dashboard, navigation, watchlist, chat, and trade validation.
- Architecture: testing-and-e2e.md, end-to-end journey section.
- Interfaces: test file using `test` and `expect` from fin-l9y and helpers from fin-fnl.
- Depends on: fin-437 (finally/test/playwright.config.ts), fin-l9y (finally/test/fixtures/base.ts), fin-fnl (finally/test/api/helpers.ts)
- Consumed by: the Chromium suite.
- Acceptance:
  - The journey passes only when the backend stays up for the full run.
- Verify: `cd finally/test && npx playwright test e2e.spec.ts --project=chromium`

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard smoke tests: heading loads, health endpoint returns ok.
- Architecture: testing-and-e2e.md, dashboard spec section.
- Interfaces: Playwright tests using `dashboard` and `request` fixtures.
- Depends on: fin-437 (finally/test/playwright.config.ts), fin-l9y (finally/test/fixtures/base.ts)
- Consumed by: the Chromium suite.
- Acceptance:
  - The heading is visible on "/".
  - `GET /api/health` returns 200 with `{"status":"ok"}`.
- Verify: `cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium`

## Future considerations

- Compose-based CI run of the playwright service is deferred to the release phase.

