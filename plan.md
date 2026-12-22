# Implementation plan: testing-release (Phase 8)

## Scope

This phase covers exactly the nine `testing-release` required paths. Bead IDs come from `bd list --limit=0 ` output in this session. No beads are created or deleted for this phase. Three beads are open (fin-437, fin-6n4, fin-ylu). Six are closed from earlier attempts (fin-zxx, fin-q4v, fin-l9y, fin-fnl, fin-a45, fin-73f). Closed status does not waive acceptance: each path must still pass the shared gate.

Shared gate (the only accepted phase proof):

`(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

Partial spec runs, `--list` parses, and type checks alone do not satisfy the gate.

## Queue order

Unresolved work runs first, then already-closed artifacts. Dependencies are expressed with `Depends on:`.

1. fin-437, fin-6n4, fin-ylu (open)
2. fin-zxx, fin-q4v, fin-l9y, fin-fnl, fin-a45, fin-73f (closed; re-verified by the gate)

## Isolation requirement

Every spec file starts from the $10,000 seed. The shared SQLite DB is seeded once per webServer run, so earlier specs must not deplete cash for later ones (for example `Insufficient cash`). The polecat chooses one mechanism that matches architecture.md and the SPEC testing section:
- a per-run fresh DB path configured in `finally/test/playwright.config.ts`, or
- a fixture in `finally/test/fixtures/base.ts` that re-seeds state before each test.

The mechanism must not change `finally/test/specs/*` files outside this phase's required paths. Verification is the full gate from a clean DB.

## Bead map

### fin-437: finally/test/playwright.config.ts
- Scope: Chromium project; `testMatch` covers `e2e.spec.ts` and `specs/**/*.spec.ts`; webServer rebuilds the frontend and starts uvicorn on port 8010; owns the per-run DB reset path for the isolation requirement.
- Architecture: testing-and-e2e config section.
- Interfaces: default export from `defineConfig`; `baseURL` from `BASE_URL`, defaulting to `http://127.0.0.1:8010`.
- Depends on: `finally/test/fixtures/base.ts` (fin-l9y).
- Consumed by: fin-6n4.
- Acceptance: `workers: 1`; `reuseExistingServer` is false under CI; `webServer.url` is `/api/health`; the DB starts from the $10,000 seed for the full run.
- Verify: `(cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`. The `--list` form is rejected and must not be used.

### fin-6n4: finally/test/docker-compose.test.yml
- Scope: multi-service compose harness. The `app` service runs the built image; the `playwright` service reaches it over the internal network. The healthcheck uses Python `urllib`, not curl.
- Architecture: testing-and-e2e harness section; Phase 8 deliverable.
- Interfaces: service `app` on port 8010; env `PORT`, `LLM_MOCK`, `START_MARKET_TASK`; named volume `finally-data`.
- Depends on: `finally/Dockerfile`, `finally/test/playwright.config.ts` (fin-437).
- Consumed by: fin-ylu (`finally/test/e2e.spec.ts`), fin-73f (`finally/test/specs/dashboard.spec.ts`).
- Acceptance: `app` reaches healthy; the `playwright` service runs `npx playwright test --project=chromium`; `down -v` removes the volume so each run starts from the seed.
- Verify: `docker compose -f finally/test/docker-compose.test.yml config` validates, followed by the full gate.

### fin-zxx: finally/planning/PLAN.md
- Scope: this planning document, kept consistent with the Bead map above.
- Architecture: planning artifact for the active phase.
- Acceptance: lists every testing-release `required_files` path exactly once, each with a real bead ID from `bd list`.
- Verify: `test -f finally/planning/PLAN.md`.

### fin-q4v: finally/test/pages/dashboard.page.ts
- Scope: `DashboardPage` with `goto`, `expectLoaded`, and locators for heading, cash, and connection indicator; exports `DEFAULT_TICKERS` (ten symbols).
- Architecture: Page Objects section.
- Depends on: none.
- Consumed by: fin-l9y, fin-73f, fin-ylu.
- Acceptance: `expectLoaded` asserts the FinAlly heading, `$10,000` cash, a connection indicator, and all ten default tickers.
- Verify: full gate.

### fin-l9y: finally/test/fixtures/base.ts
- Scope: extends Playwright `test` with a `dashboard` fixture that navigates to `/` and waits for the SSE connection. Owns the per-test re-seed if the isolation mechanism uses fixtures.
- Architecture: shared fixtures section.
- Depends on: fin-q4v.
- Consumed by: fin-437, fin-73f, fin-ylu.
- Acceptance: waits up to 15s for a connected or live indicator before handing the page to the test.
- Verify: full gate.

### fin-fnl: finally/test/api/helpers.ts
- Scope: REST helpers for `GET /api/portfolio` and `GET /api/watchlist`, and for comparing positions and cash. Also used for trade and heatmap reads in the golden path.
- Architecture: API helpers section.
- Depends on: none.
- Consumed by: fin-ylu, fin-73f.
- Acceptance: each helper returns parsed JSON and throws on non-2xx responses.
- Verify: full gate.

### fin-a45: finally/backend/tests/test_api.py
- Scope: pytest coverage of the HTTP surface: health, portfolio, watchlist, and trade routes.
- Architecture: backend test section.
- Depends on: backend routes from earlier phases.
- Acceptance: `LLM_MOCK=true uv run pytest -q` passes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest -q`, followed by the full gate.

### fin-ylu: finally/test/e2e.spec.ts
- Scope: top-level end-to-end golden path, run against a fresh DB.
- Architecture: e2e spec section.
- Depends on: fin-l9y, fin-fnl, fin-q4v (via fixtures).
- Acceptance:
  - Load the dashboard via the shared `dashboard` fixture; verify `/api/health` and the seeded $10,000 state.
  - Buy shares of a default ticker through the trading panel; verify the new position appears in the positions table and in the portfolio heatmap, and that cash decreases.
  - Sell some or all of that position; verify the position is reduced or removed, cash is restored by the sale proceeds, and the heatmap updates.
  - Confirm the P&L snapshot advances after the trades (the latest snapshot total differs from the value read before the buy).
- Verify: full gate.

### fin-73f: finally/test/specs/dashboard.spec.ts
- Scope: first-load dashboard assertions and the `/api/health` response.
- Architecture: dashboard spec section.
- Depends on: fin-q4v, fin-l9y.
- Acceptance: the first-load test asserts heading, cash, connection indicator, and ten tickers; the health test expects status 200 with `status: ok`.
- Verify: full gate.

## Future considerations

Items outside Phase 8 are deferred to their own phases. They are not added to any bead here.
