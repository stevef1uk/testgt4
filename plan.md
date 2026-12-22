# Implementation plan - testing-release

## Phase scope

Active delivery phase: testing-release (Testing and Release). This plan covers exactly the nine active-phase required files and the beads that own them. Other paths in architecture.md belong to other phases and are not part of this bead map.

Phase verification gate (used as Verify for every bead below):

test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

Queue order: remaining open work and verification debt is listed before already-green artifacts. Real fixture and import dependencies are recorded in the Depends on fields.

## Bead map

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: Docker E2E harness (app plus playwright services) that runs the Chromium Playwright suite against the real application container.
- Architecture: architecture.md section E2E / integration testing (Harness); docs/specs/testing-and-e2e.md section Docker Compose Test Harness.
- Interfaces: service app with build context .. (the finally directory), port 8010:8010, LLM_MOCK=true in its environment, and healthcheck curl -f http://localhost:8010/api/health; service playwright mounting the rig source at /app, BASE_URL=http://app:8010, depending on app being healthy, and running npm install then npx playwright test --project=chromium from the test directory.
- Depends on: finally/Dockerfile, finally/test/playwright.config.ts, finally/test/package.json
- Consumed by: Docker E2E verification run (docker compose -f test/docker-compose.test.yml ...)
- Acceptance:
  - app.build.context resolves to the rig worktree root containing finally/Dockerfile and builds the real multi-stage Dockerfile; the container exposes port 8010 and runs with LLM_MOCK=true.
  - app.healthcheck probes curl -f http://localhost:8010/api/health with retries so Playwright waits for readiness.
  - playwright mounts the rig source, waits for app to be healthy, sets BASE_URL=http://app:8010, and its command changes into the test directory, runs npm install, then npx playwright test --project=chromium (never --list).
  - Teardown via docker compose -f test/docker-compose.test.yml down -v removes the fresh application volume so each run starts from the default 10000 dollar seed and ten watchlist tickers.
  - No leftover template-variable placeholder comments; docker compose -f test/docker-compose.test.yml config succeeds.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-zxx: finally/planning/PLAN.md
- Scope: testing-release planning artifact describing the test infrastructure and the full-suite verification and release gate.
- Architecture: architecture.md section Phased delivery, Requirements, testing-release (PLAN.md plus Playwright config, Docker test harness, page objects, fixtures, API helpers, backend test_api.py, e2e.spec.ts, dashboard.spec.ts).
- Interfaces: Markdown document; no code exports.
- Depends on: <none>
- Consumed by: testing-release QA and release review
- Acceptance:
  - finally/planning/PLAN.md exists and describes the testing-release deliverables: Playwright config, Docker test harness, page objects, fixtures, API helpers, backend pytest suite and Chromium E2E suite.
  - It names the full-suite verification command (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium) and states release criteria of zero failures and zero skips.
  - It records that LLM_MOCK=true is used for LLM-exercising tests and that test data is reset via the Docker compose volume teardown (down -v) so runs are isolated.
  - No placeholder or TODO text; content is specific to testing-release rather than an earlier phase.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Chromium spec verifying first load, seeded state, connection status, and dashboard composition.
- Architecture: architecture.md section E2E / integration testing (Specs: dashboard); docs/specs/testing-and-e2e.md section Mandatory E2E Test Scenarios, Dashboard.
- Interfaces: uses the dashboard fixture from finally/test/fixtures/base.ts and Playwright expect.
- Depends on: finally/test/fixtures/base.ts, finally/test/pages/dashboard.page.ts, finally/test/package.json
- Consumed by: testing-release Chromium gate (npx playwright test --project=chromium)
- Acceptance:
  - First load asserts getByText('FinAlly') and the 10000 dollar cash balance (cash-balance) are visible and the page title contains FinAlly.
  - Default watchlist renders all ten tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX; at least one ticker price matches a dollar-prefixed numeric pattern.
  - getByTestId('connection-status') is visible and reports connected; the page is dark-themed (body background near #0d1117 or #1a1a2e).
  - Composed components are visible simultaneously: FinAlly heading, connection-status, cash-balance, Watchlist, Market overview, price chart, portfolio-summary, positions-table, trading-panel, Chat assistant.
  - Tests assert real rendered content (never HTTP 200 or isVisible alone) and use semantic locators only; no skipped or always-pass tests; npx playwright test --project=chromium runs this spec green.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level golden-path E2E journey driven through real browser interaction and API helpers.
- Architecture: architecture.md section E2E / integration testing, Top-level E2E (load dashboard, buy a position, watch it appear in the positions table and heatmap, sell it, confirm the P&L history snapshot advances); docs/specs/testing-and-e2e.md section Mandatory E2E Test Scenarios.
- Interfaces: imports test and expect from finally/test/fixtures/base.ts and request helpers from finally/test/api/helpers.ts wrapping GET /api/portfolio, POST /api/portfolio/trade, GET /api/watchlist, POST /api/watchlist, DELETE /api/watchlist/{ticker}, POST /api/chat.
- Depends on: finally/test/fixtures/base.ts, finally/test/api/helpers.ts, finally/test/pages/dashboard.page.ts, finally/test/package.json
- Consumed by: testing-release Chromium gate (npx playwright test --project=chromium)
- Acceptance:
  - Golden path: load the dashboard, buy a position (for example 5 AAPL) through a real browser interaction (click/type/submit), verify the position appears in the positions table and heatmap, sell part of it (for example 3 AAPL), and confirm the P&L history snapshot count advances via GET /api/portfolio/history.
  - Assert real rendered DOM and API state changes (default 10000 dollar cash, ten default tickers) and never HTTP 200 or isVisible alone or placeholder text.
  - Uses the shared dashboard fixture and API helpers so state is deterministic and isolated under LLM_MOCK=true; any chat step asserts clean assistant text and a Trade Fill badge when a mock trade executes.
  - No trivial always-pass tests, no skipped tests, no uncaught /_next/static 404s or console errors; npx playwright test --project=chromium executes this spec to exit code 0 with zero skips.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-437: finally/test/playwright.config.ts
- Scope: configure Playwright so the testing-release gate is self-contained (starts the backend webServer and runs the Chromium project).
- Architecture: architecture.md section E2E / integration testing (Config); docs/specs/testing-and-e2e.md section Playwright Configuration.
- Interfaces: exported defineConfig object with projects [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }], baseURL process.env.BASE_URL || 'http://localhost:8010', webServer command 'cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010', webServer url http://127.0.0.1:8010/api/health, reuseExistingServer !process.env.CI, timeout 30000.
- Depends on: finally/test/package.json, finally/backend/app/main.py, finally/frontend/out/index.html
- Consumed by: finally/test/specs/dashboard.spec.ts, finally/test/e2e.spec.ts, all Chromium phase-gate invocations
- Acceptance:
  - Config lives at finally/test/playwright.config.ts, discovers e2e.spec.ts and specs/**/*.spec.ts, and defines a single chromium project using devices['Desktop Chrome'].
  - baseURL is process.env.BASE_URL || 'http://localhost:8010'; test timeout 30s, assertion timeout 60s, retries 1, and reporter includes html with open never plus list.
  - webServer command is cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010, probes http://127.0.0.1:8010/api/health, uses reuseExistingServer !process.env.CI, and has timeout 30000 so the Chromium gate starts the app without an externally started server.
  - Trace and screenshot capture on failure enabled (trace on-first-retry); --list is never used as verification.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: provide the DashboardPage page object with semantic locators for the main dashboard.
- Architecture: architecture.md section E2E / integration testing (Page objects); docs/specs/testing-and-e2e.md section Directory Layout and Page Objects and Selector Rules.
- Interfaces: exported DashboardPage class whose locators are keyed on the SPEC data-testid and aria-label values (FinAlly heading, cash-balance, connection-status, watchlist rows, trading panel, chat).
- Depends on: <none>
- Consumed by: finally/test/fixtures/base.ts, finally/test/specs/dashboard.spec.ts, finally/test/e2e.spec.ts
- Acceptance:
  - DashboardPage is exported from finally/test/pages/dashboard.page.ts and can navigate to / and assert dashboard content is rendered.
  - Locators use semantic selectors (getByRole, getByText, getByTestId, getByLabel) and never raw CSS selectors.
  - Page object covers the dashboard elements listed in docs/specs/testing-and-e2e.md Mandatory E2E Test Scenarios, Dashboard (FinAlly heading, 10000 dollar cash, connection status, watchlist, portfolio summary, positions table, trading panel, chat assistant).
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-l9y: finally/test/fixtures/base.ts
- Scope: shared Playwright fixtures for the suite, including the dashboard fixture that waits for the SSE connection indicator to report connected.
- Architecture: architecture.md section E2E / integration testing (Fixtures and helpers); docs/specs/testing-and-e2e.md section Directory Layout (fixtures/base.ts shared fixtures: page, API helpers).
- Interfaces: exports Playwright test (extended with a dashboard fixture built from DashboardPage) and expect.
- Depends on: finally/test/pages/dashboard.page.ts
- Consumed by: finally/test/specs/dashboard.spec.ts, finally/test/e2e.spec.ts
- Acceptance:
  - finally/test/fixtures/base.ts exports test and expect extended with the shared page and dashboard fixture.
  - The fixture waits for the SSE connection status indicator (data-testid connection-status) to report connected before the test body runs, matching architecture.md line 461.
  - Specs import only from this fixture plus allowed helpers and never redefine locators inline.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-fnl: finally/test/api/helpers.ts
- Scope: API request helpers wrapping the canonical REST routes so testing-release specs can seed and verify state without depending on UI ordering.
- Architecture: architecture.md section E2E / integration testing (Fixtures and helpers); docs/specs/testing-and-e2e.md section Directory Layout (api/helpers.ts).
- Interfaces: wrappers around GET /api/portfolio, POST /api/portfolio/trade, GET /api/watchlist, POST /api/watchlist, DELETE /api/watchlist/{ticker}, POST /api/chat using Playwright APIRequestContext and the configured baseURL, plus GET /api/health.
- Depends on: finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/routes_watchlist.py, finally/backend/app/api/routes_chat.py
- Consumed by: finally/test/e2e.spec.ts
- Acceptance:
  - finally/test/api/helpers.ts exports request-helper functions for the canonical routes above and accepts APIRequestContext from Playwright.
  - Helper calls go through relative paths resolved against baseURL; no hard-coded host or port.
  - Only testing-release specs (e2e.spec.ts, dashboard.spec.ts) may import this module; the watchlist-market-ui spec keeps using inline Playwright request calls.
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-a45: finally/backend/tests/test_api.py
- Scope: backend API integration tests for status codes, response shapes, and error handling.
- Architecture: architecture.md section Unit tests (finally/backend/tests/test_api.py: status codes, response shapes, error handling); docs/specs/testing-and-e2e.md section Unit Tests.
- Interfaces: pytest tests using FastAPI TestClient against create_app in finally/backend/app/main.py, covering canonical routes and SPEC error responses (4xx for invalid trades, 422 for empty chat message).
- Depends on: finally/backend/app/main.py, finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/routes_watchlist.py, finally/backend/app/api/routes_chat.py
- Consumed by: backend pytest gate (cd finally/backend && LLM_MOCK=true uv run pytest -q)
- Acceptance:
  - Tests assert status codes and JSON response shapes for the API routes and error cases described in SPEC (invalid trade, insufficient cash, and oversell leave state unchanged; empty chat message returns 422).
  - Every LLM-exercising test sets or assumes LLM_MOCK=true and is deterministic; no network calls.
  - No trivial always-pass tests; full pytest suite runs with zero failures and zero skips under (cd finally/backend && LLM_MOCK=true uv run pytest -q).
- Verify: test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

## Dependency and queue notes

- finally/test/fixtures/base.ts and finally/test/pages/dashboard.page.ts are imported by both dashboard.spec.ts and e2e.spec.ts; they are queued before those specs because they are real import dependencies.
- finally/test/api/helpers.ts is imported only by e2e.spec.ts; it is queued before e2e.spec.ts.
- finally/test/docker-compose.test.yml and finally/test/playwright.config.ts are queued first because the shared Chromium gate cannot run correctly without a valid harness and config.
- finally/backend/tests/test_api.py is a substantive existing backend suite queued last as the green backend-gate artifact.
- No new beads are created here: all nine active-phase required files already have beads (fin-6n4, fin-zxx, fin-73f, fin-ylu, fin-437, fin-q4v, fin-l9y, fin-fnl, fin-a45). Later-phase paths are not part of this map.
