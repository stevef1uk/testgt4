# Implementation plan — testing-release

Active phase: testing-release (Testing & Release). This plan covers only the nine paths in required_files. Later phases get their own beads. Unresolved beads are listed first so the shared verification gate is driven by remaining work.

Phase verification (shared gate for this phase):
`test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

## Bead map

### fin-93c: finally/test/playwright.config.ts
- Scope: Playwright configuration for the e2e suite. Test match covers e2e.spec.ts and specs/**/*.spec.ts. Chromium project uses the Desktop Chrome device. Workers are 1 and fullyParallel is false.
- Architecture: testing-and-e2e.md (Playwright layout and base URL). Config lives under finally/test/.
- Interfaces: default export defineConfig({ testDir, testMatch, use: { baseURL, trace }, webServer, projects }).
- Depends on: <none>
- Consumed by: finally/test/docker-compose.test.yml (fin-yon), finally/test/e2e.spec.ts (fin-ylu), finally/test/specs/dashboard.spec.ts (fin-73f)
- Acceptance: baseURL defaults to http://127.0.0.1:8010 and honours BASE_URL. When BASE_URL is set, webServer is undefined. Retries are 1 when CI is set. The html reporter is configured with open never.
- Verify: cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium

### fin-yon: finally/test/docker-compose.test.yml
- Scope: Compose harness with an app service built from finally/Dockerfile on port 8010 and a playwright service that runs the suite against http://app:8010. A named volume finally-data gives a fresh database per run.
- Architecture: testing-and-e2e.md (docker compose E2E harness and teardown with down -v).
- Interfaces: services app and playwright; volume finally-data.
- Depends on: finally/test/playwright.config.ts (fin-93c)
- Consumed by: the testing-release QA gate.
- Acceptance: app healthcheck polls /api/health until status 200. playwright waits on app service_healthy. Environment sets BASE_URL, LLM_MOCK=true and START_MARKET_TASK=1. The playwright command runs npx playwright test --project=chromium --config=test/playwright.config.ts.
- Verify: docker compose -f finally/test/docker-compose.test.yml config

### fin-zxx: finally/planning/PLAN.md
- Scope: Planning artifact for the active phase. It records the bead map and acceptance criteria.
- Architecture: architecture.md (planning artifacts section).
- Interfaces: none (documentation).
- Depends on: <none>
- Consumed by: planner validation.
- Acceptance: file exists and has a Bead map section with real bead IDs from bd list --limit=0 .
- Verify: test -f finally/planning/PLAN.md

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: DashboardPage page object. Exports DEFAULT_TICKERS (ten default tickers) and class DashboardPage with goto and expectLoaded.
- Architecture: testing-and-e2e.md (page object layer).
- Interfaces: export const DEFAULT_TICKERS; export class DashboardPage.
- Depends on: <none>
- Consumed by: finally/test/fixtures/base.ts (fin-l9y), finally/test/specs/dashboard.spec.ts (fin-73f)
- Acceptance: heading, finAllyHeading, cashValue ($10,000) and connectionIndicator locators exist. expectLoaded asserts every default ticker is visible.
- Verify: test -f finally/test/pages/dashboard.page.ts

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared Playwright fixture. Provides a dashboard fixture that navigates to / and waits for a connected or live status.
- Architecture: testing-and-e2e.md (shared fixtures).
- Interfaces: export const test (extends base with dashboard), export { expect }.
- Depends on: finally/test/pages/dashboard.page.ts (fin-q4v)
- Consumed by: finally/test/specs/dashboard.spec.ts (fin-73f), finally/test/e2e.spec.ts (fin-ylu)
- Acceptance: dashboard fixture uses DashboardPage.goto. Connection wait timeout is 15 seconds.
- Verify: test -f finally/test/fixtures/base.ts

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helper functions for the e2e suite that call backend endpoints directly.
- Architecture: api-contracts.md (endpoints used by tests).
- Interfaces: exported request helpers per architecture.
- Depends on: <none>
- Consumed by: finally/test/e2e.spec.ts (fin-ylu)
- Acceptance: helpers return parsed JSON and surface non-2xx responses as errors.
- Verify: test -f finally/test/api/helpers.ts

### fin-a45: finally/backend/tests/test_api.py
- Scope: Backend API tests covering health and core endpoints in mock LLM mode.
- Architecture: testing-and-e2e.md (backend unit and API tests).
- Interfaces: pytest test functions only.
- Depends on: backend app routes (earlier phases)
- Consumed by: testing-release QA gate.
- Acceptance: GET /api/health returns 200 with status ok; core endpoints are asserted for HTTP status codes, JSON response shapes, and non-2xx error responses; tests run with LLM_MOCK=true.
- Verify: cd finally/backend && LLM_MOCK=true uv run pytest -q

### fin-ylu: finally/test/e2e.spec.ts
- Scope: Top-level end-to-end spec entry file.
- Architecture: testing-and-e2e.md (e2e flows).
- Interfaces: Playwright test file; imports from fixtures/base.ts.
- Depends on: finally/test/fixtures/base.ts (fin-l9y), finally/test/api/helpers.ts (fin-fnl)
- Consumed by: finally/test/playwright.config.ts (fin-93c)
- Acceptance: one golden-path test: buy a ticker, observe position and heatmap update, sell, and confirm the portfolio history snapshot advances; runs under chromium and uses the dashboard fixture.
- Verify: cd finally/test && npx playwright test e2e.spec.ts --project=chromium

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard spec. Checks FinAlly heading, $10,000 cash, connection indicator and all ten default tickers. Also checks GET /api/health returns status ok.
- Architecture: testing-and-e2e.md (dashboard scenarios) and api-contracts.md (health).
- Interfaces: Playwright test file.
- Depends on: finally/test/fixtures/base.ts (fin-l9y), finally/test/pages/dashboard.page.ts (fin-q4v)
- Consumed by: finally/test/playwright.config.ts (fin-93c)
- Acceptance: first-load test passes. Health test expects status 200 and body status ok.
- Verify: cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium
