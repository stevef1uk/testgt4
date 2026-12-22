# Implementation plan — testing-release

Active phase: Testing & Release. Only the nine `required_files` below are in scope. Beads are reused from the existing rig bead set; no duplicates are created. Paths are repo-relative under `finally/`.

## Bead map

### fin-zxx: finally/planning/PLAN.md
- Scope: Planning artifact for the testing-release phase.
- Architecture: architecture.md testing-release section.
- Interfaces: none (documentation artifact).
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists at finally/planning/PLAN.md and lists the nine testing-release paths.
- Verify: test -f finally/planning/PLAN.md

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page object for the dashboard at "/" using role-based locators only.
- Architecture: architecture.md frontend e2e page objects; SPEC frontend-ui.
- Interfaces: class DashboardPage { goto(): Promise<void>; expectLoaded(): Promise<void> }.
- Depends on: <none>
- Consumed by: fin-l9y, fin-73f.
- Acceptance: goto navigates to "/"; expectLoaded asserts the first heading is visible.
- Verify: cd finally/test && npx tsc --noEmit

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers for /api/health, /api/portfolio, /api/watchlist.
- Architecture: architecture.md API test helpers; SPEC api-contracts.
- Interfaces: getHealth(request): Promise<number>; getPortfolio(request): Promise<unknown>; getWatchlist(request): Promise<unknown>.
- Depends on: <none>
- Consumed by: fin-ylu, fin-73f.
- Acceptance: each helper calls its documented route and returns status or parsed JSON.
- Verify: cd finally/test && npx tsc --noEmit

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared Playwright fixture `dashboard` that yields a navigated DashboardPage.
- Architecture: architecture.md e2e fixtures.
- Interfaces: export const test (base extended with the dashboard fixture); export { expect }.
- Depends on: fin-q4v.
- Consumed by: fin-73f, fin-ylu.
- Acceptance: the dashboard fixture calls goto() before use.
- Verify: cd finally/test && npx tsc --noEmit

### fin-437: finally/test/playwright.config.ts
- Scope: Playwright config for the chromium project; testMatch covers e2e.spec.ts and specs/**/*.spec.ts.
- Architecture: architecture.md test configuration; SPEC testing-and-e2e.
- Interfaces: default export from defineConfig; baseURL from BASE_URL (default http://127.0.0.1:8010); webServer builds frontend and starts uvicorn on port 8010 with LLM_MOCK=true and START_MARKET_TASK=1.
- Depends on: <none> (the compose harness depends on this file, not the reverse).
- Consumed by: fin-6n4, fin-73f, fin-ylu.
- Acceptance: workers=1; retries=1 when CI is set; webServer url is http://127.0.0.1:8010/api/health; chromium project uses Desktop Chrome.
- Verify: cd finally/test && npx playwright test --list --project=chromium

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: Compose harness with an app service on port 8010 and a playwright service that runs the chromium project against http://app:8010.
- Architecture: architecture.md docker test harness; SPEC testing-and-e2e.
- Interfaces: app healthcheck is `curl -f http://localhost:8010/api/health`; playwright depends_on app with condition service_healthy.
- Depends on: fin-437.
- Consumed by: fin-ylu.
- Acceptance: app environment includes PORT=8010, LLM_MOCK=true, START_MARKET_TASK=1; playwright command runs `npx playwright test --project=chromium --config=test/playwright.config.ts`.
- Verify: docker compose -f finally/test/docker-compose.test.yml config

### fin-a45: finally/backend/tests/test_api.py
- Scope: Backend API tests (pytest) for health, portfolio, and watchlist endpoints with LLM_MOCK=true.
- Architecture: architecture.md backend tests; SPEC api-contracts.
- Interfaces: test functions exercise the FastAPI app from app.main.
- Depends on: <none> (exercises app modules from earlier phases).
- Consumed by: <none>
- Acceptance: GET /api/health returns status ok; portfolio and watchlist routes return the documented JSON shape.
- Verify: cd finally/backend && LLM_MOCK=true uv run pytest -q tests/test_api.py

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard smoke spec: SPA loads at "/" and /api/health reports ok.
- Architecture: architecture.md spec layout under test/specs.
- Interfaces: test.describe('dashboard') with two tests using the dashboard fixture and request context.
- Depends on: fin-l9y, fin-q4v, fin-fnl, fin-437.
- Consumed by: <none>
- Acceptance: the heading is visible; /api/health returns 200 with body status "ok".
- Verify: cd finally/test && npx playwright test specs/dashboard.spec.ts --project=chromium

### fin-ylu: finally/test/e2e.spec.ts
- Scope: End-to-end spec for the full user flow against the running app.
- Architecture: architecture.md e2e suite; SPEC testing-and-e2e.
- Interfaces: Playwright test file importing the shared fixtures and api helpers.
- Depends on: fin-l9y, fin-fnl, fin-437, fin-6n4.
- Consumed by: <none>
- Acceptance: the dashboard loads; health and watchlist helpers respond as documented.
- Verify: cd finally/test && npx playwright test e2e.spec.ts --project=chromium

## Execution order

Work top to bottom where a `Depends on:` edge exists: fin-zxx, fin-q4v, fin-fnl, fin-l9y, fin-437, fin-6n4, fin-a45, fin-73f, fin-ylu.

## Verification gate

All nine required files are present, backend pytest passes with LLM_MOCK=true, and the chromium Playwright project passes.
