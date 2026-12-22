# Implementation plan: testing-release

## Scope

Active delivery phase `testing-release` covers nine files under `finally/`:
the Playwright harness, the Docker Compose test harness, the page object and
fixtures, the API helpers, the backend API test module, and the e2e and
dashboard specs. Later-phase files get their own beads and are out of scope.

Bead status note: `bd list --limit=0 --all` reports these nine beads as closed (✓). This
plan records their intended acceptance. Reopening or re-verifying them is the
job of sync-planning or QA, not of this file.

## Bead map

### fin-zxx: finally/planning/PLAN.md
- Scope: planning artifact for the foundation support work.
- Architecture: architecture.md, "Repository-level and script files".
- Acceptance:
  - The file exists and lists the support deliverables (env defaults, SQLite
    schema init, lifecycle scripts, `.gitignore`, CI).
  - Its verification block lists every path it depends on.
- Verify: `test -f finally/planning/PLAN.md`

### fin-437: finally/test/playwright.config.ts
- Scope: Playwright configuration for the e2e suite.
- Architecture: architecture.md, "E2E harness files"; docs/specs/testing-and-e2e.md.
- Acceptance:
  - `testMatch` covers `e2e.spec.ts` and `specs/**/*.spec.ts`.
  - `baseURL` defaults to `http://127.0.0.1:8010` and honours `BASE_URL`.
  - `webServer` builds the frontend and starts uvicorn on port 8010 with
    `LLM_MOCK=true`, and waits on `/api/health`.
  - The `chromium` project uses the Desktop Chrome device.
- Verify: `test -f finally/test/playwright.config.ts`

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: compose harness with an `app` service and a `playwright` runner.
- Architecture: architecture.md, "E2E harness files".
- Acceptance:
  - `app` builds from the repo context and exposes port 8010.
  - `app` has a healthcheck on `/api/health`.
  - `playwright` waits for `app` to be healthy and runs
    `npx playwright test --project=chromium`.
- Verify: `test -f finally/test/docker-compose.test.yml`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: page object for the dashboard at `/`.
- Architecture: architecture.md, "E2E harness files".
- Acceptance:
  - `goto()` navigates to `/`.
  - `expectLoaded()` asserts that the main heading is visible.
  - Selectors are role-based only.
- Verify: `test -f finally/test/pages/dashboard.page.ts`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: shared Playwright fixture for the dashboard.
- Architecture: architecture.md, "E2E harness files".
- Acceptance:
  - Exports `test` with a `dashboard` fixture that is already navigated.
  - Re-exports `expect`.
- Depends on: fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Verify: `test -f finally/test/fixtures/base.ts`

### fin-fnl: finally/test/api/helpers.ts
- Scope: API helper functions for health, portfolio and watchlist.
- Architecture: architecture.md, "E2E harness files"; docs/specs/api-contracts.md.
- Acceptance:
  - `getHealth` returns the HTTP status of `/api/health`.
  - `getPortfolio` and `getWatchlist` return parsed JSON from their routes.
- Verify: `test -f finally/test/api/helpers.ts`

### fin-a45: finally/backend/tests/test_api.py
- Scope: backend API tests for the routes exercised by the e2e suite.
- Architecture: architecture.md, "Backend files".
- Acceptance:
  - `/api/health` returns 200 with `status: ok`.
  - Portfolio and watchlist routes return the seeded defaults (`$10,000`
    cash, 10 tickers).
  - Tests run with `LLM_MOCK=true`.
- Verify: `test -f finally/backend/tests/test_api.py`

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level end-to-end spec imported by the Playwright config.
- Architecture: architecture.md, "E2E harness files"; docs/specs/testing-and-e2e.md.
- Acceptance:
  - Covers the core flow: dashboard load, watchlist, portfolio and trade.
  - Uses the fixtures from `finally/test/fixtures/base.ts`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-fnl (`finally/test/api/helpers.ts`).
- Verify: `test -f finally/test/e2e.spec.ts`

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: dashboard smoke spec.
- Architecture: architecture.md, "E2E harness files".
- Acceptance:
  - The heading loads through the `dashboard` fixture.
  - `/api/health` returns 200 with `status: ok`.
- Depends on: fin-l9y (`finally/test/fixtures/base.ts`), fin-q4v (`finally/test/pages/dashboard.page.ts`).
- Verify: `test -f finally/test/specs/dashboard.spec.ts`

## Verification

Phase gate, from `fin/mayor/rig`:

    test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts

## Future considerations

- Expanding the e2e suite to cover trading and chat flows is deferred to
  later phases that own those specs.
