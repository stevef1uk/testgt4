# Implementation plan

## Scope

Testing-release phase only. Nine implement beads cover the Playwright config, the Docker Compose test harness, page objects, fixtures, API helpers, the backend API test, the E2E golden path, and the dashboard spec. Bead IDs below come from the planning sync validated against `bd list --limit=0 ` in this session. Later phases own their own beads.

## Bead map

Queue order: unresolved harness debt first, then the remaining test files. Dependency edges are listed so the polecat sees wiring without reading the whole plan.

### fin-q5r: finally/test/docker-compose.test.yml
- Scope: Test harness that starts the app image and runs Playwright against it on the compose network.
- Architecture: architecture.md §Testing-release and docs/specs/testing-and-e2e.md "Docker Compose Test Harness". The `app` service builds `context: ..` (the real multi-stage `finally/Dockerfile`). The `playwright` service does NOT use a `Dockerfile.playwright`, which architecture.md does not define; use the published Playwright image (`image: mcr.microsoft.com/playwright:v1.x-jammy`, pinned to the version in `finally/test/package.json`).
- Interfaces: services `app` (port 8010, healthcheck `curl -f http://localhost:8010/api/health`) and `playwright`.
- Depends on: `finally/Dockerfile`, `finally/test/playwright.config.ts`.
- Consumed by: `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts`.
- Acceptance:
  - The `playwright` service mounts `..:/app` (not `../:/src:ro`) with `working_dir: /app/test`.
  - `BASE_URL=http://app:8010`, `LLM_MOCK=true`, `CI=1` are set for the playwright service.
  - The playwright service depends on `app` with `condition: service_healthy`.
  - The command runs `npm install && npx playwright test --project=chromium`.
  - No reference to `Dockerfile.playwright` anywhere in the file.
  - Teardown uses a fresh `finally-data` volume so each run starts from the `$10,000` seed.
- Verify: `cd finally && docker compose -f test/docker-compose.test.yml config`

### fin-437: finally/test/playwright.config.ts
- Scope: Single chromium project, `baseURL` `http://localhost:8010`, trace and screenshot on failure.
- Architecture: `webServer` runs `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010`, health-checked at `http://127.0.0.1:8010/api/health`; `reuseExistingServer` is `!process.env.CI`.
- Depends on: `finally/backend/app/main.py`.
- Consumed by: `finally/test/fixtures/base.ts`, `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts`.
- Acceptance:
  - Exactly one project named `chromium`.
  - `webServer.command` and `url` match the architecture values.
  - Trace and screenshot are set to on-failure.
- Verify: `test -f finally/test/playwright.config.ts && grep -q "chromium" finally/test/playwright.config.ts`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: Shared `dashboard` fixture that navigates to `/` and waits for the SSE connection indicator to report connected.
- Architecture: architecture.md §Fixtures and helpers.
- Interfaces: `export const test` extending Playwright `base` with `dashboard: DashboardPage`; `export { expect }`.
- Depends on: `finally/test/pages/dashboard.page.ts`.
- Consumed by: `finally/test/specs/dashboard.spec.ts`, `finally/test/e2e.spec.ts`.
- Acceptance:
  - Fixture navigates to `/` before each test.
  - Fixture waits for the SSE connection status to report connected.
  - Exports `test` and `expect`.
- Verify: `test -f finally/test/fixtures/base.ts`

### fin-fnl: finally/test/api/helpers.ts
- Scope: REST wrappers for `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, `POST /api/chat`.
- Architecture: architecture.md §Fixtures and helpers; only testing-release specs may import this module.
- Interfaces: `getHealth`, `getPortfolio`, `getWatchlist` (existing signatures); add trade, watchlist add/remove, and chat helpers.
- Depends on: none.
- Consumed by: `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts`.
- Acceptance:
  - Each helper hits the canonical route from api-contracts.md.
  - Helpers return parsed JSON or status as typed.
- Verify: `test -f finally/test/api/helpers.ts`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: Page object for the single-page dashboard at `/`.
- Architecture: role-based locators only unless a selector is documented in SPEC.md.
- Interfaces: `class DashboardPage` with `goto()` and `expectLoaded()`.
- Depends on: none.
- Consumed by: `finally/test/fixtures/base.ts`, `finally/test/specs/dashboard.spec.ts`.
- Acceptance:
  - `goto()` navigates to `/`.
  - `expectLoaded()` asserts a visible heading.
- Verify: `test -f finally/test/pages/dashboard.page.ts`

### fin-03k: finally/test/specs/dashboard.spec.ts
- Scope: Dashboard spec checks rendered content on first load (SPEC section 1).
- Architecture: architecture.md §Requirement mapping row 1.
- Depends on: `finally/test/fixtures/base.ts`, `finally/test/pages/dashboard.page.ts`, `finally/frontend/app/page.tsx`.
- Consumed by: `finally/test/e2e.spec.ts`.
- Acceptance:
  - Asserts the eleven UI modules render on first load with real content.
  - Zero console errors and zero 404s for `/_next/static/*`.
- Verify: `test -f finally/test/specs/dashboard.spec.ts`

### fin-r9v: finally/test/e2e.spec.ts
- Scope: E2E golden path from SPEC section 5.
- Architecture: architecture.md §E2E golden path.
- Depends on: `finally/test/fixtures/base.ts`, `finally/test/api/helpers.ts`, `finally/test/specs/dashboard.spec.ts`.
- Consumed by: none.
- Acceptance:
  - Covers load, watchlist, trade, and chat through the real UI.
  - Uses `expect` from `base.ts`; no `--list` execution.
- Verify: `test -f finally/test/e2e.spec.ts`

### fin-a45: finally/backend/tests/test_api.py
- Scope: Backend API tests with `LLM_MOCK=true`.
- Architecture: architecture.md §Testing-release backend gate.
- Depends on: `finally/backend/app/main.py`.
- Consumed by: none.
- Acceptance:
  - Exercises `/api/health`, `/api/portfolio`, and `/api/watchlist` through `create_app`.
  - No trivial always-pass tests.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest -q)`

### fin-5q3: finally/planning/PLAN.md
- Scope: Planning artifact for the testing-release phase.
- Architecture: this file is the phase plan.
- Depends on: none.
- Consumed by: none.
- Acceptance:
  - File exists and is at least 1506 bytes.
  - Bead map lists each required path once.
- Verify: `test -f finally/planning/PLAN.md`

## Phase verification

`test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

## Future considerations

- None beyond the testing-release scope.
