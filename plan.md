# Implementation plan: testing-release (Phase 8)

## Scope

Phase 8 delivers the end-to-end validation harness and release gate for FinAlly.
Only the nine `required_files` below are in scope. Later phases own any other
paths. Shared gate: `(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`.

Queue order: every bead appears after the beads named in its `Depends on:` line.
Among ready beads, unresolved work comes first. The order is:
fin-5q3, fin-437, fin-q4v, fin-l9y, fin-fnl, fin-q5r, fin-03k, fin-r9v, fin-a45.

## Bead map

### fin-5q3: finally/planning/PLAN.md
- Scope: this planning artifact for the active phase, with the verification gate and acceptance criteria.
- Architecture: delivery-phases.md Phase 8 mandatory verification command.
- Interfaces: none (documentation).
- Depends on: none.
- Consumed by: fin-q5r (acceptance references).
- Acceptance: lists the nine testing-release required_files and the mandatory verification command.
- Acceptance: states that `--list` enumeration does not satisfy the gate.
- Verify: `test -f finally/planning/PLAN.md`

### fin-437: finally/test/playwright.config.ts
- Scope: Playwright config with the chromium project, base URL, timeouts, reporters, and webServer.
- Architecture: testing-and-e2e.md section 2 (Playwright Configuration, `finally/test/playwright.config.ts`).
- Interfaces: default export of the Playwright config object.
- Depends on: none.
- Consumed by: fin-q5r (`finally/test/docker-compose.test.yml`).
- Acceptance: `baseURL` is `process.env.BASE_URL || 'http://localhost:8010'`.
- Acceptance: timeout 30s per test, 60s per assertion, retries 1.
- Acceptance: single `chromium` project using `devices['Desktop Chrome']`.
- Verify: `cd finally/test && npx playwright test --project=chromium` (full run is the gate)

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page Object for the dashboard using role-based locators only.
- Architecture: testing-and-e2e.md section 2 (Page Objects and selector rules, `finally/test/pages/dashboard.page.ts`).
- Interfaces: `DashboardPage` with `goto()` and `expectLoaded()`.
- Depends on: none.
- Consumed by: fin-l9y (`finally/test/fixtures/base.ts`), fin-03k (`finally/test/specs/dashboard.spec.ts`), fin-r9v (`finally/test/e2e.spec.ts`).
- Acceptance: uses `getByRole` or `getByText`, never raw CSS selectors.
- Acceptance: `goto()` navigates to `/`.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: shared Playwright fixture `dashboard` that provides a navigated `DashboardPage`.
- Architecture: testing-and-e2e.md section 2 (`finally/test/fixtures/base.ts`).
- Interfaces: `test` (extended from `@playwright/test`) and `expect`.
- Depends on: fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: fin-r9v (`finally/test/e2e.spec.ts`), fin-03k (`finally/test/specs/dashboard.spec.ts`).
- Acceptance: the `dashboard` fixture calls `goto()` before handing the page object to the test.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for health, portfolio, and watchlist checks used by e2e tests.
- Architecture: testing-and-e2e.md section 2 (`finally/test/api/helpers.ts`).
- Interfaces: `getHealth`, `getPortfolio`, `getWatchlist` taking an `APIRequestContext`.
- Depends on: none.
- Consumed by: fin-r9v (`finally/test/e2e.spec.ts`).
- Acceptance: `getHealth` returns the numeric status.
- Acceptance: `getPortfolio` and `getWatchlist` return parsed JSON from `/api/portfolio` and `/api/watchlist`.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-q5r: finally/test/docker-compose.test.yml
- Scope: compose harness with an `app` service built from `finally/` and a `playwright` service that runs the suite against `http://app:8010`.
- Architecture: testing-and-e2e.md section 2 (Docker Compose Test Harness).
- Interfaces: `app` service exposes port 8010, healthcheck `curl -f http://localhost:8010/api/health`, environment `LLM_MOCK=true`.
- Depends on: fin-437 (`finally/test/playwright.config.ts`), fin-5q3 (`finally/planning/PLAN.md`).
- Consumed by: none.
- Acceptance: `app.build.context` is `..` so the real multi-stage `Dockerfile` builds.
- Acceptance: `playwright` depends on `app` with `condition: service_healthy`, sets `BASE_URL=http://app:8010`, and mounts `..:/app`.
- Acceptance: `LLM_MOCK=true` is set for the app in all test runs.
- Verify: `docker compose -f finally/test/docker-compose.test.yml config -q`

### fin-03k: finally/test/specs/dashboard.spec.ts
- Scope: dashboard load, layout, and connection status tests.
- Architecture: testing-and-e2e.md section 3 (Dashboard table, `finally/test/specs/dashboard.spec.ts`).
- Interfaces: uses `test` from `finally/test/fixtures/base.ts` and `DashboardPage`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: none.
- Acceptance: fresh load shows the `FinAlly` heading, `$10,000`, and the page title containing `FinAlly`.
- Acceptance: the default watchlist renders all ten tickers.
- Acceptance: at least one price matches `$[\d,.]+`; `connection-status` is visible.
- Acceptance: the complete component composition is visible at once.
- Verify: `cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium`

### fin-r9v: finally/test/e2e.spec.ts
- Scope: root smoke and user-journey spec that imports the shared fixtures and runs the mandatory happy path.
- Architecture: testing-and-e2e.md section 2 (`finally/test/e2e.spec.ts` root smoke and journeys) and section 3 (mvp happy path scenario).
- Interfaces: `test` and `expect` re-exported from `finally/test/fixtures/base.ts`; API helpers from `finally/test/api/helpers.ts`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-fnl (`finally/test/api/helpers.ts`), fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: none.
- Acceptance: fresh load shows the `FinAlly` heading, `$10,000` cash, and all ten default tickers (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX).
- Acceptance: one real browser interaction (click or type) changes DOM or API state and the test asserts the change.
- Acceptance: assertions check rendered content, not HTTP 200 alone.
- Verify: `cd finally/test && npx playwright test e2e.spec.ts --project=chromium`

### fin-a45: finally/backend/tests/test_api.py
- Scope: API integration tests for status codes, response shapes, and error handling on `/api/health`, `/api/portfolio`, `/api/watchlist`.
- Architecture: testing-and-e2e.md section 1 (API integration `finally/backend/tests/test_api.py`).
- Interfaces: pytest tests use the FastAPI app from `finally/backend/app/main.py`.
- Depends on: none (backend routes already exist in earlier phases).
- Consumed by: none.
- Acceptance: `/api/health` returns 200 with the expected body.
- Acceptance: `/api/portfolio` returns cash, positions, and total value with the documented shapes.
- Acceptance: invalid trade and watchlist requests return the documented error status codes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q tests/test_api.py`

## Future considerations

- Trading, portfolio, chat, SSE, and navigation specs belong to their own beads in this phase's later queue and are not gated here.
