# Testing & Release Plan

## Scope

Deliver the testing and release artifacts for the testing-release phase:
the Playwright end-to-end harness (config, fixtures, page objects, API helpers,
and specs), the Docker Compose test harness with a fresh per-run data volume,
and the backend API test module. Application UI and backend behaviour are
owned by earlier phases and are exercised here, not reimplemented.

## Acceptance

- `finally/test/pages/dashboard.page.ts` exposes `DashboardPage` with `goto()`
  to "/" and `expectLoaded()`, which asserts the FinAlly heading, the $10,000
  cash value, a connection indicator, and the ten default tickers.
- `finally/test/fixtures/base.ts` provides a `dashboard` fixture that waits for
  the SSE connection indicator to report connected before yielding the page.
- `finally/test/api/helpers.ts` wraps health, portfolio, watchlist, trade,
  watchlist add/remove, and chat API routes.
- `finally/test/specs/dashboard.spec.ts` verifies first load and the health
  endpoint.
- `finally/test/docker-compose.test.yml` mounts a `finally-data` volume on the
  app service and declares it at top level, so teardown with `down -v` removes
  it and each E2E run starts from the $10,000 seed.
- `finally/test/playwright.config.ts` runs the chromium project against the
  backend on port 8010.
- `finally/backend/tests/test_api.py` passes under `LLM_MOCK=true`.

## Verification

test -f finally/planning/PLAN.md
test -f finally/test/playwright.config.ts
test -f finally/test/docker-compose.test.yml
test -f finally/test/pages/dashboard.page.ts
test -f finally/test/fixtures/base.ts
test -f finally/test/api/helpers.ts
test -f finally/backend/tests/test_api.py
test -f finally/test/e2e.spec.ts
test -f finally/test/specs/dashboard.spec.ts

## Verification

test -f finally/planning/PLAN.md
test -f finally/scripts/start_mac.sh
test -f finally/scripts/stop_mac.sh
test -f finally/scripts/start_windows.ps1
test -f finally/scripts/stop_windows.ps1
test -f finally/.env
test -f finally/.gitignore
test -f finally/.github/workflows/ci.yml
test -f finally/db/.gitkeep
test -f finally/backend/db/schema.py