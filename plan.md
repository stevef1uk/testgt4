# Implementation plan — testing-release

## Bead map

Execution queue: unresolved work first, ordered by dependency. Each block names one required file from this phase only. Bead IDs come from `bd list --limit=0 --status=open,in_progress` in this session. No beads are created by this plan.

### fin-r9v: finally/test/e2e.spec.ts

- Scope: root smoke test and the golden path from docs/specs/testing-and-e2e.md section 3: load, 10 tickers, buy 5 AAPL, verify position, sell 3 AAPL, verify cash, add PYPL, remove NFLX, chat "What's my portfolio?", verify heatmap.
- Architecture: architecture.md, E2E root spec (`finally/test/e2e.spec.ts`).
- Interfaces: Playwright test file importing `test` and `expect` from fixtures/base.ts.
- Depends on: fin-03k, fin-l9y, fin-q4v, fin-fnl, fin-437 (specs import DashboardPage, fixtures, API helpers, playwright config).
- Consumed by: phase Verify command.
- Acceptance:
  - Fresh load shows `FinAlly` heading and `$10,000` cash.
  - Default watchlist renders AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
  - Buy 5 AAPL reduces cash by 5 times the displayed price and shows a position row with qty 5.
  - Sell 3 AAPL increases cash and leaves qty 2.
  - Adding PYPL shows it in the watchlist; removing NFLX leaves 10 rows total including PYPL.
  - Chat reply is non-empty text and never raw `{...}` JSON.
  - Browser interaction rule: at least one test drives click, type, and submit, then asserts the DOM or API state change.
  - File must exist on disk at `finally/test/e2e.spec.ts` before Verify passes.
- Verify: `test -f finally/test/e2e.spec.ts && (cd finally/test && npm install --ignore-scripts && npx playwright test e2e.spec.ts --project=chromium)`
- Close rule: `fin-r9v` closes only after Verify passes.

### fin-q5r: finally/test/docker-compose.test.yml

- Scope: test harness with `app` (built from `..`, LLM_MOCK=true, healthcheck on `/api/health`) and `playwright` (mounts `..:/app`, BASE_URL `http://app:8010`).
- Architecture: architecture.md, docker harness.
- Interfaces: services `app` and `playwright`.
- Depends on: fin-437 (playwright command runs its config).
- Consumed by: phase Verify command and docker-based E2E runs.
- Acceptance:
  - `app.build.context` is `..` and the real multi-stage Dockerfile is used.
  - `app` sets `LLM_MOCK=true` and healthchecks `curl -f http://localhost:8010/api/health`.
  - `playwright` sets `BASE_URL=http://app:8010` and runs `cd /app/test && npm install && npx playwright test --project=chromium`.
- Verify: `cd finally && docker compose -f test/docker-compose.test.yml config`
- Close rule: `fin-q5r` closes only after Verify passes.

### fin-5q3: finally/planning/PLAN.md

- Scope: this planning artifact. It exists and is non-empty.
- Architecture: architecture.md, planning directory.
- Interfaces: none (document only).
- Depends on: `<none>`.
- Consumed by: phase Verify command (existence check).
- Acceptance:
  - File exists at `finally/planning/PLAN.md` under the rig worktree.
  - File is non-empty and contains the Bead map for this phase.
- Verify: `test -s finally/planning/PLAN.md`
- Close rule: `fin-5q3` closes only after Verify passes.

### fin-a45: finally/backend/tests/test_api.py

- Scope: pytest API tests against the FastAPI app with `LLM_MOCK=true`. Covers status codes, response shapes, and error handling for the endpoints in docs/specs/api-contracts.md.
- Architecture: architecture.md, backend unit tests (`finally/backend/tests/test_api.py`).
- Interfaces: test functions only; uses the app instance and HTTP client fixtures. No production symbols are defined here.
- Depends on: `<none>` (backend app modules already exist from earlier phases).
- Consumed by: fin-fnl (endpoint shapes), fin-437 (Verify runs pytest via the phase gate).
- Acceptance:
  - `GET /api/health` returns 200 with a success body (SPEC health contract).
  - Portfolio read returns the seeded starting cash of $10,000 on a fresh database.
  - Buy with insufficient cash returns a 4xx error and leaves cash unchanged.
  - Sell of more shares than owned returns a 4xx error and leaves the position unchanged.
  - Watchlist add of a duplicate ticker does not create a second row.
  - Watchlist remove returns the list without the removed ticker.
  - LLM mock route returns structured output that parses without raw JSON leaking into the reply text.
  - Tests assert concrete values (quantities, cash amounts, ticker names), not only status codes.
  - No `assert True`, empty test classes, or import-only tests.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q`
- Close rule: `fin-a45` closes only after Verify passes.

### fin-q4v: finally/test/pages/dashboard.page.ts

- Scope: Page Object for the main dashboard with semantic locators for every mandatory component. This file has no dependency on the fixture file; the fixture imports it.
- Architecture: architecture.md, E2E layout (`finally/test/pages/`).
- Interfaces: class `DashboardPage` with methods for heading, connection status, cash balance, watchlist rows, positions table, trade bar, and chat panel.
- Depends on: `<none>`.
- Consumed by: fin-l9y (fixture wraps DashboardPage), fin-03k, fin-r9v.
- Acceptance:
  - Locators use `getByRole('heading', { name: 'FinAlly' })`, `getByTestId('connection-status')`, `getByTestId('cash-balance')`, `getByTestId('portfolio-summary')`, `getByTestId('positions-table')`, `getByTestId('trading-panel')`.
  - Ticker row lookup takes a ticker symbol and returns a locator for that row.
  - No raw CSS selectors.
- Verify: `test -s finally/test/pages/dashboard.page.ts`
- Close rule: `fin-q4v` closes only after Verify passes.

### fin-fnl: finally/test/api/helpers.ts

- Scope: API helper functions used by specs to seed and read state: portfolio, watchlist, and trade calls.
- Architecture: architecture.md, E2E layout (`finally/test/api/`).
- Interfaces: exported async helpers that wrap `fetch` against `process.env.BASE_URL` for portfolio, watchlist, and trade calls.
- Depends on: fin-a45 (endpoint shapes asserted by backend tests).
- Consumed by: fin-l9y (fixture), fin-03k, fin-r9v (specs).
- Acceptance:
  - Each helper returns parsed JSON and throws on non-2xx responses.
  - Portfolio helper exposes cash balance and positions as typed values.
  - Watchlist helper returns a list of ticker strings.
  - Helpers never reset the database (reset happens through the compose harness).
- Verify: `test -s finally/test/api/helpers.ts`
- Close rule: `fin-fnl` closes only after Verify passes.

### fin-l9y: finally/test/fixtures/base.ts

- Scope: Playwright fixtures providing the DashboardPage page object and API helpers to specs.
- Architecture: architecture.md, E2E layout (`finally/test/fixtures/`).
- Interfaces: a Playwright `test` export extended with fixtures for DashboardPage and API helpers.
- Depends on: fin-q4v (imports the DashboardPage class), fin-fnl (imports API helpers).
- Consumed by: fin-03k, fin-r9v, fin-437.
- Acceptance:
  - Exports an extended `test` object so specs import one symbol.
  - Fixture for the dashboard page object navigates to `/` and waits for the `FinAlly` heading.
  - No raw CSS selectors in fixture code; locators use getByRole, getByText, getByTestId, or getByLabel.
- Verify: `test -s finally/test/fixtures/base.ts`
- Close rule: `fin-l9y` closes only after Verify passes.

### fin-437: finally/test/playwright.config.ts

- Scope: Playwright configuration per docs/specs/testing-and-e2e.md section 2.
- Architecture: architecture.md, E2E config.
- Interfaces: default export config object.
- Depends on: fin-a45 (backend under test), fin-l9y (test directory structure).
- Consumed by: fin-r9v (Verify runs Playwright with this config).
- Acceptance:
  - `baseURL` is `process.env.BASE_URL || 'http://localhost:8010'`.
  - Timeout is 30s per test and 60s per assertion; retries is 1.
  - Single project named `chromium` using `devices['Desktop Chrome']`.
  - Reporter is `[['html', { open: 'never' }], ['list']]`.
  - `webServer` runs `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010` with url `http://127.0.0.1:8010/api/health`, `reuseExistingServer: !process.env.CI`, timeout 30000.
- Verify: `test -f finally/test/playwright.config.ts && grep -q 'port 8010' finally/test/playwright.config.ts`
- Close rule: `fin-437` closes only after Verify passes.

### fin-03k: finally/test/specs/dashboard.spec.ts

- Scope: dashboard load, layout, and connection status per docs/specs/testing-and-e2e.md section 3.
- Architecture: architecture.md, E2E specs (`finally/test/specs/`).
- Interfaces: Playwright spec using DashboardPage and fixtures.
- Depends on: fin-l9y, fin-q4v, fin-fnl.
- Consumed by: fin-r9v (shares helpers), phase Verify command.
- Acceptance:
  - Page title contains `FinAlly`; `$10,000` is visible on fresh load.
  - All 10 default tickers are visible: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
  - At least one ticker price matches `$[\d,.]+`.
  - `connection-status` is visible and reports the connected state.
  - Body background is close to `#0d1117` or `#1a1a2e`.
  - Complete composition: heading, connection-status, cash-balance, Watchlist, Market overview, price chart, portfolio-summary, positions-table, trading-panel, and Chat assistant are visible together.
  - Cash balance decreases after a buy and increases after a sell (via API helper or UI trade).
- Verify: the phase Verify command (see Phase context).
- Close rule: `fin-03k` closes only after Verify passes.

## Phase context

Active delivery phase `testing-release` only. Later phases start automatically after QA `all_passed`.

- Phase verification: `test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

## Future considerations

- Specs listed in docs/specs/testing-and-e2e.md (watchlist, trading, portfolio, chat, sse, navigation, mvp) are owned by earlier or later phases. They are not beads in this phase.
