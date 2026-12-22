# Implementation plan — testing-release

Active phase: Testing & Release (`testing-release`). Scope is limited to the nine `required_files` for this phase, using the exact repo-relative paths under `finally/`. Beads are the closed implement beads from `bd list --limit=0 --all` in this session; no beads were created or deleted.

## Phase verification gate

The phase is complete only when every command below passes from the town root:

test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

Playwright must execute the tests in Chromium and exit 0 (zero failed, zero skipped). Enumeration-only runs do not satisfy any bead.

## Bead map

Execution order: dependencies first, then remaining work.

### fin-zxx: finally/planning/PLAN.md
- Scope: This plan artifact for the testing-release phase.
- Architecture: architecture.md testing-release section.
- Interfaces: none (documentation artifact).
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists and maps every testing-release required path to exactly one bead below.
- Verify: test -f finally/planning/PLAN.md

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page object for the dashboard at "/" using role-based locators only.
- Architecture: architecture.md testing-release section; SPEC frontend-ui; testing-and-e2e.md Page Objects.
- Interfaces: `class DashboardPage { goto(): Promise<void>; expectLoaded(): Promise<void> }`.
- Depends on: <none>
- Consumed by: finally/test/fixtures/base.ts (fin-l9y), finally/test/specs/dashboard.spec.ts (fin-73f), finally/test/e2e.spec.ts (fin-ylu).
- Acceptance: `goto()` navigates to "/"; `expectLoaded()` asserts the first heading is visible with real rendered text.
- Verify: cd finally/test && npx tsc --noEmit

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for `/api/health`, `/api/portfolio`, `/api/watchlist`, and portfolio history reads.
- Architecture: testing-and-e2e.md section 2 (finally/test/api/helpers.ts); api-contracts.md endpoint shapes.
- Interfaces: `getHealth(request): Promise<number>`, `getPortfolio(request): Promise<unknown>`, `getWatchlist(request): Promise<unknown>`.
- Depends on: <none>
- Consumed by: finally/test/specs/dashboard.spec.ts (fin-73f), finally/test/e2e.spec.ts (fin-ylu).
- Acceptance: each helper returns the real HTTP status or parsed JSON body from the documented route; no helper swallows errors.
- Verify: cd finally/test && npx tsc --noEmit

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared Playwright fixture `dashboard` that yields a DashboardPage already navigated to "/".
- Architecture: testing-and-e2e.md section 2 (finally/test/fixtures/base.ts).
- Interfaces: `export const test` extending base with `dashboard: DashboardPage`; re-exports `expect`.
- Depends on: fin-q4v (finally/test/pages/dashboard.page.ts).
- Consumed by: finally/test/specs/dashboard.spec.ts (fin-73f), finally/test/e2e.spec.ts (fin-ylu).
- Acceptance: the fixture calls `dashboard.goto()` before `use`; no test body navigates manually.
- Verify: cd finally/test && npx tsc --noEmit

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard smoke spec covering fresh load, rendering of the 10 default tickers, and `$` prefixed prices.
- Architecture: testing-and-e2e.md section 3 (Dashboard table); SPEC frontend-ui.
- Interfaces: test cases consume `test` and `DashboardPage` from finally/test/fixtures/base.ts.
- Depends on: fin-l9y (finally/test/fixtures/base.ts), fin-fnl (finally/test/api/helpers.ts).
- Consumed by: finally/test/playwright.config.ts (fin-437, testMatch).
- Acceptance: heading "FinAlly" visible; `$10,000` cash visible on fresh start; AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX all visible; at least one price matches `$[\d,.]+`; `connection-status` visible; `/api/health` returns 200 with `{status:"ok"}`.
- Verify: cd finally/test && npx playwright test --project=chromium specs/dashboard.spec.ts

### fin-ylu: finally/test/e2e.spec.ts
- Scope: Root end-to-end golden-path journey through the real browser and API.
- Architecture: testing-and-e2e.md section 3 (Full Happy Path); section 4 (Browser Interaction Rule).
- Interfaces: consumes `test` from finally/test/fixtures/base.ts and helpers from finally/test/api/helpers.ts.
- Depends on: fin-q4v, fin-l9y, fin-fnl.
- Consumed by: finally/test/playwright.config.ts (fin-437, testMatch).
- Acceptance (golden path, in order, each step asserts real DOM or API state):
  1. Load dashboard; 10 default tickers visible.
  2. Buy 5 AAPL through the trade bar; cash decreases by 5 × AAPL price; position row shows AAPL with qty 5.
  3. Verify the position in the positions table and that the portfolio heatmap contains a rectangle for AAPL.
  4. Confirm `/api/portfolio/history` returns at least one snapshot after the buy; record the count.
  5. Sell 3 AAPL; cash increases; position qty becomes 2.
  6. Confirm `/api/portfolio/history` snapshot count advances past the post-buy count (P&L history snapshot advances).
  7. Add PYPL to the watchlist and remove NFLX; PYPL present, NFLX absent.
  8. Chat "What's my portfolio?"; non-empty assistant reply that is not raw JSON.
  9. Heatmap still renders after the sell.
- Verify: cd finally/test && npx playwright test --project=chromium e2e.spec.ts

### fin-437: finally/test/playwright.config.ts
- Scope: Chromium project; webServer builds the frontend and starts the backend with `LLM_MOCK=true`; `testMatch` covers `e2e.spec.ts` and `specs/**/*.spec.ts`.
- Architecture: testing-and-e2e.md section 2 (Playwright configuration).
- Interfaces: default export config with `projects: [{ name: 'chromium' }]`.
- Depends on: fin-73f, fin-ylu.
- Consumed by: finally/test/docker-compose.test.yml (fin-6n4).
- Acceptance: `baseURL` honours `BASE_URL`; `workers: 1`; `retries` is 1 in CI; reporter includes list and html with `open: 'never'`; webServer health URL is `/api/health`.
- Verify: test -f finally/test/playwright.config.ts && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: App container built from the real Dockerfile plus a Playwright container reaching `http://app:8010` over the compose network.
- Architecture: testing-and-e2e.md section 2 (Docker Compose Test Harness).
- Interfaces: services `app` (healthcheck `curl -f http://localhost:8010/api/health`) and `playwright` (depends on healthy `app`).
- Depends on: fin-437 (finally/test/playwright.config.ts).
- Consumed by: none.
- Acceptance: `app.build.context` is `..`; `LLM_MOCK=true`; `playwright` sets `BASE_URL=http://app:8010`; the run command executes the chromium project to exit code 0.
- Verify: cd finally && docker compose -f test/docker-compose.test.yml up --build --abort-on-container-exit

### fin-a45: finally/backend/tests/test_api.py
- Scope: API integration tests for status codes, response shapes, and error handling across health, portfolio, and watchlist routes.
- Architecture: testing-and-e2e.md section 1 (API integration); api-contracts.md.
- Interfaces: pytest tests using the FastAPI test client against `app.main`.
- Depends on: <none>
- Consumed by: none.
- Acceptance: `/api/health` returns 200; invalid trade returns 4xx with an error body; unknown route returns 404; response shapes match api-contracts.md.
- Verify: cd finally/backend && LLM_MOCK=true uv run pytest -q tests/test_api.py

## Future considerations

- The remaining specs (watchlist, trading, portfolio, chat, sse, navigation, mvp) belong to other phases' beads and are not in this phase's bead map.
