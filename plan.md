# Implementation plan

## Scope

Active phase `testing-release` (Testing & Release). Nine implement beads cover the nine paths in `required_files`. No beads are created or reopened for other phases.

## Phase verification command (canonical)

`test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

The Playwright step uses the single `chromium` project defined in architecture.md. No second project is declared. `testMatch` in `finally/test/playwright.config.ts` must include both `e2e.spec.ts` and `specs/**/*.spec.ts`, so the one `--project=chromium` invocation executes the golden path spec as well as the dashboard spec. Partial runs, `--list` parses, and type checks alone do not satisfy the gate.

## Isolation requirement

Every run starts from the $10,000 seed on a fresh DB:
1. `finally/test/playwright.config.ts` webServer removes `../db/finally.db` at the start of each run, so the backend re-seeds at startup. `reuseExistingServer` is `!process.env.CI`.
2. Single project `chromium` with `workers: 1` and `fullyParallel: false`. Read-only assertions in `specs/dashboard.spec.ts` must not depend on cash state changed by `e2e.spec.ts`. The e2e spec is the only file in the phase that buys or sells; it must leave cash in a state the dashboard assertions tolerate, or run after them under the file order Playwright reports.
3. `finally/test/specs/dashboard.spec.ts` stays read-only: no trades, no watchlist writes.
4. The docker compose harness uses a fresh `finally-data` volume per run and `down -v` at teardown.

No per-test reseed is used, because architecture.md defines no reset contract.

## Queue order

Unresolved work first, closed artifacts last. Dependencies are expressed with `Depends on:`.

## Bead map

### fin-437: finally/test/playwright.config.ts
- Scope: single `chromium` project (`devices['Desktop Chrome']`), `testMatch` covering `e2e.spec.ts` and `specs/**/*.spec.ts`, `workers: 1`, `fullyParallel: false`, `retries` 1 under CI, `reporter` list and html, `use.baseURL` from `BASE_URL` defaulting to `http://127.0.0.1:8010`, `trace: 'on-first-retry'`.
- Architecture: architecture.md Playwright section (single `chromium` project, webServer health-checked at `http://127.0.0.1:8010/api/health`).
- Interfaces: default export `defineConfig({...})` with one entry in `projects`.
- Depends on: <none>
- Consumed by: fin-6n4, fin-ylu, fin-73f
- Acceptance: `projects` has exactly one entry named `chromium`; no `chromium-e2e` or other dependent project; `webServer.reuseExistingServer` is `!process.env.CI`; `webServer.url` is `http://127.0.0.1:8010/api/health`; `npx playwright test --project=chromium` discovers both `e2e.spec.ts` and `specs/dashboard.spec.ts`.
- Verify: `cd finally/test && npx playwright test --project=chromium --list` shows both spec files under the `chromium` project, then the full `npx playwright test --project=chromium` run passes.

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: `app` service built from `finally/Dockerfile` on port 8010 with `LLM_MOCK=true`, healthcheck on `/api/health`; `playwright` service runs `npx playwright test --project=chromium --config=test/playwright.config.ts`; named volume `finally-data`.
- Architecture: architecture.md Docker test harness section.
- Interfaces: compose services `app` and `playwright`.
- Depends on: fin-437
- Consumed by: fin-ylu (runs in the same canonical command)
- Acceptance: `app` reaches healthy; the `playwright` command runs `--project=chromium` only (no second project flag); `down -v` removes the volume so each run starts from the seed.
- Verify: `docker compose -f finally/test/docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from playwright && docker compose -f finally/test/docker-compose.test.yml down -v`

### fin-zxx: finally/planning/PLAN.md
- Scope: this plan document with the Bead map for the testing-release phase.
- Architecture: architecture.md planning artifacts section.
- Depends on: <none>
- Consumed by: <none>
- Acceptance: file exists, lists the nine phase paths, uses real bead IDs from `bd list --limit=0 `, and names only the single `chromium` project.
- Verify: `test -f finally/planning/PLAN.md`

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: `DashboardPage` with `goto`, `expectLoaded`, `heading`, `finAllyHeading`, `cashValue`, `connectionIndicator`; exported `DEFAULT_TICKERS` with the ten default tickers.
- Architecture: architecture.md page objects section.
- Interfaces: `export class DashboardPage`, `export const DEFAULT_TICKERS`.
- Depends on: <none>
- Consumed by: fin-l9y, fin-73f
- Acceptance: locators are role-based where possible; `expectLoaded` asserts FinAlly heading, cash value, connection indicator, and all ten tickers.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-l9y: finally/test/fixtures/base.ts
- Scope: `test` extended with a `dashboard` fixture that navigates to `/` and waits for a connected status before handing off.
- Architecture: architecture.md fixtures section.
- Interfaces: `export const test`, `export { expect }`.
- Depends on: fin-q4v
- Consumed by: fin-73f, fin-ylu
- Acceptance: fixture waits up to 15 seconds for connected or live status; exported `expect` is the Playwright expect.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-fnl: finally/test/api/helpers.ts
- Scope: typed helpers for calling `/api/health`, portfolio, and watchlist endpoints from specs.
- Architecture: architecture.md API helpers section.
- Interfaces: exported async helper functions taking a Playwright `APIRequestContext`.
- Depends on: <none>
- Consumed by: fin-ylu
- Acceptance: helpers return parsed JSON and throw on non-2xx responses.
- Verify: `cd finally/test && npx tsc --noEmit`

### fin-a45: finally/backend/tests/test_api.py
- Scope: pytest coverage for the health route and the seeded portfolio state under `LLM_MOCK=true`.
- Architecture: architecture.md backend test section.
- Depends on: <none>
- Consumed by: <none>
- Acceptance: tests assert `status` is `ok` on `/api/health` and cash equals 10000 on first load; no skips.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q`

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level golden path against the fresh DB: buy and sell in the portfolio, watchlist update, chat mock response. This is the only file in the phase that mutates cash.
- Architecture: architecture.md E2E section.
- Depends on: fin-l9y, fin-fnl, fin-437, fin-6n4
- Consumed by: <none>
- Acceptance: runs under the single `chromium` project; passes with zero failures and zero skips; no console errors or 404s for `/_next/static/*`.
- Verify: `cd finally/test && npx playwright test --project=chromium e2e.spec.ts`

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: read-only first-load assertions: FinAlly heading, $10,000 cash, connection indicator, ten default tickers; backend health responds ok.
- Architecture: architecture.md dashboard spec section.
- Depends on: fin-q4v, fin-l9y, fin-437
- Consumed by: <none>
- Acceptance: no trades or watchlist writes; passes under the single `chromium` project.
- Verify: `cd finally/test && npx playwright test --project=chromium specs/dashboard.spec.ts`

## Future considerations

- Cross-file ordering of read-only and mutating specs inside one project relies on Playwright file order. If QA observes cash-dependent failures, the fix belongs in a later phase that defines a reset contract.
