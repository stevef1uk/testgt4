# Implementation plan: testing-release (Phase 8)

## Scope

Phase 8 delivers the end-to-end validation harness and release gate for FinAlly.
Only the nine `required_files` below are in scope. Later phases own any other
paths. Each bead below maps to exactly one required file.

## Phase gate (verification order)

Run these checks in this order. Each `test -f` must pass before the commands
that depend on it run. Shared gate:

```
test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)
```

`--list` enumeration does not satisfy the gate. Zero failures and zero skips are required.

Queue order: every bead appears after the beads named in its `Depends on:` line.
Unresolved work comes first among ready beads. Order:
fin-5q3, fin-437, fin-q4v, fin-l9y, fin-fnl, fin-q5r, fin-03k, fin-r9v, fin-a45.

## Bead map

### fin-5q3: finally/planning/PLAN.md
- Scope: this planning artifact for the active phase, with the phase gate and acceptance criteria.
- Architecture: delivery-phases.md Phase 8 mandatory verification command; architecture.md `## Delivery phases` (testing-release).
- Interfaces: none (documentation).
- Depends on: none.
- Consumed by: fin-q5r (acceptance references this gate).
- Acceptance: lists the nine testing-release required_files and the mandatory verification command.
- Acceptance: states that `--list` enumeration does not satisfy the gate.
- Verify: `test -f finally/planning/PLAN.md`

### fin-437: finally/test/playwright.config.ts
- Scope: Playwright config with the chromium project, base URL, timeouts, reporters, and webServer.
- Architecture: testing-and-e2e.md section 2 (Playwright Configuration); architecture.md E2E section.
- Interfaces: default export of the Playwright config object.
- Depends on: none.
- Consumed by: fin-q5r (`finally/test/docker-compose.test.yml`).
- Acceptance: `baseURL` is `process.env.BASE_URL || 'http://localhost:8010'`.
- Acceptance: timeout 30s per test, 60s per assertion, retries 1.
- Acceptance: single `chromium` project using `devices['Desktop Chrome']`.
- Acceptance: `webServer` runs `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010`, health-checked at `http://127.0.0.1:8010/api/health`, with `reuseExistingServer: !process.env.CI`.
- Verify: `cd finally/test && npx playwright test --project=chromium` (full run is the gate)

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page Object for the dashboard using role-based locators only.
- Architecture: testing-and-e2e.md section 2 (Page Objects and selector rules).
- Interfaces: `DashboardPage` with `goto()` and `expectLoaded()`.
- Depends on: none.
- Consumed by: fin-l9y (`finally/test/fixtures/base.ts`), fin-03k (`finally/test/specs/dashboard.spec.ts`), fin-r9v (`finally/test/e2e.spec.ts`).
- Acceptance: uses `getByRole` or `getByText`, never raw CSS selectors.
- Acceptance: `goto()` navigates to `/`.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: shared Playwright fixture `dashboard` that provides a navigated `DashboardPage`.
- Architecture: testing-and-e2e.md section 2 (Fixtures). Architecture also requires the fixture to wait for the SSE connection status indicator to report connected before each test.
- Interfaces: `test` (extended from `@playwright/test`) and `expect`.
- Depends on: fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: fin-r9v (`finally/test/e2e.spec.ts`), fin-03k (`finally/test/specs/dashboard.spec.ts`).
- Acceptance: the `dashboard` fixture calls `goto()` before handing the page object to the test.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for health, portfolio, and watchlist checks used by e2e tests.
- Architecture: testing-and-e2e.md section 2 (API helpers wrap canonical REST routes).
- Interfaces: `getHealth`, `getPortfolio`, `getWatchlist` taking an `APIRequestContext`.
- Depends on: none.
- Consumed by: fin-r9v (`finally/test/e2e.spec.ts`).
- Acceptance: `getHealth` returns the numeric status.
- Acceptance: `getPortfolio` and `getWatchlist` return parsed JSON from `/api/portfolio` and `/api/watchlist`.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-q5r: finally/test/docker-compose.test.yml
- Scope: compose harness with an `app` service built from the repository root (`finally/Dockerfile`) and a `playwright` service that runs the suite against `http://app:8010`.
- Architecture: testing-and-e2e.md section 2 (Docker Compose Test Harness); Docker & Deployment section.
- Interfaces: `app` service exposes port 8010, healthcheck `curl -f http://localhost:8010/api/health`, environment `LLM_MOCK=true`.
- Depends on: fin-437 (`finally/test/playwright.config.ts`), fin-5q3 (`finally/planning/PLAN.md`).
- Consumed by: none.
- Acceptance: `app.build.context` is `..` so the real multi-stage `finally/Dockerfile` builds.
- Acceptance: `LLM_MOCK=true` is set on the `app` service and on the `playwright` service so every test run is deterministic.
- Acceptance: `playwright` depends on `app` with `condition: service_healthy`, sets `BASE_URL=http://app:8010`, and mounts the repository at `..:/app`, so the suite runs against the same source tree the harness builds.
- Acceptance: a fresh named volume is used per run and removed on teardown so state never leaks between runs.
- Open reconciliation (must be resolved before this bead closes): the validated compose content currently mounts `../:/src:ro` and names `dockerfile: Dockerfile.playwright`. `Dockerfile.playwright` is not in architecture.md or the testing-release required_files, and the `/src` mount conflicts with the `..:/app` acceptance above. The polecat must either bring the compose file into line with these acceptance terms or report the contradiction to the mayor as an architecture issue. It must not add `Dockerfile.playwright` as an implement bead in this phase.
- Verify: `docker compose -f finally/test/docker-compose.test.yml config -q`

### fin-03k: finally/test/specs/dashboard.spec.ts
- Scope: dashboard load, layout, and connection status tests.
- Architecture: testing-and-e2e.md section 3 (Dashboard table).
- Interfaces: uses `test` from `finally/test/fixtures/base.ts` and `DashboardPage`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: none.
- Acceptance: fresh load shows the `FinAlly` heading, `$10,000`, and the page title containing `FinAlly`.
- Acceptance: the default watchlist renders all ten tickers.
- Acceptance: at least one price matches `$[\d,.]+`; `connection-status` is visible.
- Acceptance: the complete component composition is visible at once.
- Verify: `cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium`

### fin-r9v: finally/test/e2e.spec.ts
- Scope: root smoke and golden-path spec that imports the shared fixtures and runs the mandatory happy path.
- Architecture: testing-and-e2e.md section 2 (`finally/test/e2e.spec.ts` golden path) and section 3 (MVP happy path).
- Interfaces: `test` and `expect` re-exported from `finally/test/fixtures/base.ts`; API helpers from `finally/test/api/helpers.ts`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-fnl (`finally/test/api/helpers.ts`), fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Consumed by: none.
- Acceptance: fresh load shows the `FinAlly` heading, `$10,000` cash, and all ten default tickers (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX).
- Acceptance: golden path buys a position, sees it in the positions table and heatmap, sells it, and confirms the P&L history snapshot advances.
- Acceptance: each interactive step performs a real click or type and asserts a DOM or API state change.
- Acceptance: assertions check rendered content, not HTTP 200 alone.
- Verify: `cd finally/test && npx playwright test e2e.spec.ts --project=chromium`

### fin-a45: finally/backend/tests/test_api.py
- Scope: API integration tests for status codes, response shapes, and error handling on `/api/health`, `/api/portfolio`, `/api/watchlist`.
- Architecture: testing-and-e2e.md section 1 (API integration `finally/backend/tests/test_api.py`).
- Interfaces: pytest tests use the FastAPI app from `finally/backend/app/main.py`.
- Depends on: none (backend routes already exist in earlier phases).
- Consumed by: none.
- Acceptance: `/api/health` returns 200 with `{"status": "ok"}`.
- Acceptance: `/api/portfolio` returns cash, positions, and total value with the documented shapes.
- Acceptance: invalid trade and watchlist requests return the documented 4xx error status codes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q tests/test_api.py`

## Future considerations

- Trading, portfolio, chat, SSE, and navigation specs belong to their own beads in later phases and are not gated here.
- `Dockerfile.playwright` is referenced by the validated compose content but is absent from architecture.md. Architecture should either add it to a phase or drop the reference.
