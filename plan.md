# Implementation plan - testing-release

## Scope

Phase `testing-release` delivers the end-to-end test harness: Playwright
config, Docker compose test harness, page objects, fixtures, API helpers,
backend API test module, and the dashboard/e2e specs. Only the nine paths
below are in scope for this phase. Later phases own their own beads.
All paths are repo-relative under `finally/` exactly as listed in required_files.

## Bead map

### fin-a45: finally/backend/tests/test_api.py
- Scope: pytest module exercising the documented HTTP endpoints with LLM_MOCK=true.
- Architecture: architecture.md backend tests; SPEC api-contracts.
- Interfaces: pytest test functions only; no production exports.
- Depends on: <none> (imports the backend app from earlier phases).
- Consumed by: finally/backend/tests/test_api.py run via the backend pytest command.
- Acceptance: tests cover /api/health, /api/portfolio, /api/watchlist status codes and JSON shape per SPEC.
- Verify: `test -f finally/backend/tests/test_api.py && cd finally/backend && LLM_MOCK=true uv run pytest -q`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: DashboardPage with goto() to "/" and expectLoaded() asserting the top heading is visible.
- Architecture: architecture.md e2e page objects.
- Interfaces: `class DashboardPage { goto(): Promise<void>; expectLoaded(): Promise<void> }`.
- Depends on: <none> beyond @playwright/test.
- Consumed by: finally/test/fixtures/base.ts.
- Acceptance: role-based locators only; no DOM selectors not documented in architecture.md.
- Verify: `test -f finally/test/pages/dashboard.page.ts && cd finally/test && npx tsc --noEmit`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: extends the base test with a `dashboard` fixture that navigates to "/".
- Architecture: architecture.md e2e fixtures.
- Interfaces: exports `test` and `expect`; fixture `dashboard: DashboardPage`.
- Depends on: finally/test/pages/dashboard.page.ts.
- Consumed by: finally/test/specs/dashboard.spec.ts, finally/test/e2e.spec.ts.
- Acceptance: fixture yields a navigated DashboardPage; expect is re-exported.
- Verify: `test -f finally/test/fixtures/base.ts && cd finally/test && npx tsc --noEmit`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helpers getHealth, getPortfolio, getWatchlist against /api/health, /api/portfolio, /api/watchlist.
- Architecture: architecture.md; docs/specs/api-contracts.md.
- Interfaces: `getHealth(request): Promise<number>`, `getPortfolio(request): Promise<unknown>`, `getWatchlist(request): Promise<unknown>`.
- Depends on: @playwright/test APIRequestContext.
- Consumed by: finally/test/e2e.spec.ts.
- Acceptance: each helper hits exactly one documented endpoint; no invented routes.
- Verify: `test -f finally/test/api/helpers.ts && cd finally/test && npx tsc --noEmit`

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level end-to-end spec covering the MVP dashboard flow via fixtures and helpers.
- Architecture: architecture.md e2e section; SPEC testing-and-e2e.
- Interfaces: Playwright test file; imports `test` from finally/test/fixtures/base.ts and helpers from finally/test/api/helpers.ts.
- Depends on: finally/test/fixtures/base.ts, finally/test/api/helpers.ts.
- Consumed by: finally/test/playwright.config.ts (testMatch) and finally/test/docker-compose.test.yml.
- Acceptance: dashboard loads; health endpoint reports ok; assertions use fixtures rather than raw selectors.
- Verify: `test -f finally/test/e2e.spec.ts && cd finally/test && npx playwright test --project=chromium`

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: dashboard smoke spec: heading is visible and /api/health returns 200 with status ok.
- Architecture: architecture.md specs directory.
- Interfaces: Playwright spec file; no exports.
- Depends on: finally/test/fixtures/base.ts.
- Consumed by: finally/test/playwright.config.ts (testMatch specs/**).
- Acceptance: two tests pass against the running app.
- Verify: `test -f finally/test/specs/dashboard.spec.ts && cd finally/test && npx playwright test --project=chromium`

### fin-437: finally/test/playwright.config.ts
- Scope: Playwright config with chromium project, baseURL from BASE_URL (default http://127.0.0.1:8010), webServer building the frontend and starting uvicorn with LLM_MOCK=true.
- Architecture: architecture.md testing section; SPEC testing-and-e2e.
- Interfaces: default export `defineConfig(...)` with testMatch `e2e.spec.ts` and `specs/**/*.spec.ts`.
- Depends on: finally/test/fixtures/base.ts, finally/test/specs/dashboard.spec.ts.
- Consumed by: finally/test/docker-compose.test.yml.
- Acceptance: config loads; chromium project defined; webServer url is http://127.0.0.1:8010/api/health; retries only in CI.
- Verify: `test -f finally/test/playwright.config.ts && cd finally/test && npx playwright test --list --project=chromium`

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: services `app` (repo context, port 8010, healthcheck on /api/health) and `playwright` (depends_on app healthy, BASE_URL=http://app:8010).
- Architecture: architecture.md docker test harness.
- Interfaces: compose services `app` and `playwright`.
- Depends on: finally/test/playwright.config.ts, finally/test/e2e.spec.ts.
- Consumed by: the full e2e suite invocation.
- Acceptance: `app` healthcheck targets /api/health; playwright service mounts sources read-only and runs the chromium project.
- Verify: `test -f finally/test/docker-compose.test.yml && docker compose -f finally/test/docker-compose.test.yml config -q`

### fin-zxx: finally/planning/PLAN.md
- Scope: planning artifact for the active phase; keeps the acceptance and verification record in sync with this map.
- Architecture: architecture.md planning section.
- Interfaces: none (documentation artifact).
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists; lists the nine testing-release paths; each path maps to one bead ID from `bd list --limit=0 `.
- Verify: `test -f finally/planning/PLAN.md`

## Execution order

Unresolved work first: fin-a45 (backend API tests), then the shared fixtures
fin-q4v and fin-l9y, then helpers fin-fnl, then specs fin-73f and fin-ylu,
then config fin-437, compose harness fin-6n4, and finally fin-zxx.

## Future considerations

- Interactive UI assertions (trading, chat, watchlist page objects) belong to later phases.
