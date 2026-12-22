# Implementation plan

Phase: watchlist-market-ui (Watchlist & Market UI). Only the 10 required paths for this phase are in scope. Bead IDs come from `bd list --limit=0 ` in this session.

## Bead map

Execution order: backend route and its tests first, then frontend components, then the page object and spec. Dependencies are listed explicitly.

### fin-lv6: finally/backend/app/api/routes_watchlist.py
- Scope: Implement the watchlist router with `GET /api/watchlist`, `POST /api/watchlist` (body `{ticker}`), and `DELETE /api/watchlist/{ticker}`, per SPEC section Watchlist and architecture.md.
- Architecture: `finally/backend/app/api/routes_watchlist.py` uses repository functions for watchlist persistence; schemas `WatchlistItem` and `WatchlistAddRequest` come from `finally/backend/app/api/schemas.py`.
- Interfaces: router exposing the three routes above; GET returns current tickers with latest prices from the price cache.
- Depends on: `<none>` for this phase (repository and schemas are delivered by database-portfolio-engine).
- Consumed by: fin-5g5 (`finally/backend/tests/test_watchlist_api.py`), fin-06t (`finally/frontend/components/Watchlist.tsx`).
- Acceptance:
  - GET returns the ten seeded tickers with a price field for each.
  - POST adds a ticker; a duplicate POST does not create a second row and still returns success.
  - DELETE removes the ticker; a missing ticker returns a 4xx response, not 500.
  - No handler logic beyond what SPEC describes (YAGNI).
- Verify: `cd finally/backend && uv run python -m compileall -q app/api/routes_watchlist.py`

### fin-5g5: finally/backend/tests/test_watchlist_api.py
- Scope: pytest coverage of the watchlist API: list, add, duplicate handling, remove (architecture.md test list for this file).
- Architecture: tests call the routes via the FastAPI test client against the schema in `finally/backend/app/db/schema.sql`.
- Interfaces: test functions named by behavior, for example `test_list_returns_seeded_tickers`, `test_add_duplicate_no_second_row`, `test_remove_ticker`.
- Depends on: fin-lv6 (`finally/backend/app/api/routes_watchlist.py`).
- Consumed by: none.
- Acceptance:
  - Asserts the seeded watchlist count and that each entry has a price.
  - Asserts that adding an existing ticker leaves the row count unchanged.
  - Asserts that removing a ticker removes it from the following GET.
  - No `assert True` tests and no import-only tests.
- Verify: `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`

### fin-cto: finally/frontend/components/Header.tsx
- Scope: Header bar showing the `FinAlly` heading, portfolio cash, and the SSE connection indicator (frontend-ui spec).
- Architecture: rendered by `finally/frontend/app/page.tsx`; cash value comes from the portfolio API.
- Interfaces: default export `Header`; exposes `data-testid` and `aria-label` values listed in the frontend-ui spec for the connection indicator.
- Depends on: `<none>` (no imports from other phase-owned components).
- Consumed by: fin-rw1 owner page (`finally/frontend/app/page.tsx`, later phase).
- Acceptance:
  - Renders the `FinAlly` heading and a connection status element.
  - Contains at least one real interactive element or client-side state update; static text alone is not acceptance.
  - Not a stub; no placeholder text.
- Verify: `cd finally/frontend && npm run build`

### fin-a2d: finally/frontend/components/Sidebar.tsx
- Scope: Sidebar container that hosts the watchlist and navigation chrome per the frontend-ui spec.
- Architecture: composed by the page; contains no business logic.
- Interfaces: default export `Sidebar` accepting children or slot props.
- Depends on: fin-06t (`finally/frontend/components/Watchlist.tsx`) mounts inside it.
- Consumed by: page composition in `finally/frontend/app/page.tsx` (later phase).
- Acceptance:
  - Renders the watchlist region and a control that can toggle or select within the sidebar.
  - Has real client-side behavior (state or event handler), not only static markup.
- Verify: `cd finally/frontend && npm run build`

### fin-4t0: finally/frontend/components/MarketOverview.tsx
- Scope: Market overview panel showing the ten tickers with latest price and change, fed by the SSE price stream (`GET /api/stream/prices`).
- Architecture: reads prices from the shared price stream; no direct calls to market providers.
- Interfaces: default export `MarketOverview`.
- Depends on: `<none>` (stream route delivered by core-market-infrastructure).
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders one row per ticker with a price cell.
  - Updates the displayed price when a new stream event arrives (client state).
  - Not a static content-only screen.
- Verify: `cd finally/frontend && npm run build`

### fin-o24: finally/frontend/components/PriceChart.tsx
- Scope: Price chart for the selected ticker, using prices accumulated from the stream during the session.
- Architecture: selection state comes from the watchlist selection; chart data is client-side.
- Interfaces: default export `PriceChart` taking a `ticker` prop.
- Depends on: fin-06t (selection source via `Watchlist.tsx`) as a prop contract.
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders a chart container with a data-testid from the frontend-ui spec.
  - Changes the displayed series when the `ticker` prop changes.
- Verify: `cd finally/frontend && npm run build`

### fin-06t: finally/frontend/components/Watchlist.tsx
- Scope: Watchlist panel listing tickers with latest prices, a flash animation on price change, an add-ticker input, and a remove control per row.
- Architecture: calls `GET /api/watchlist`, `POST /api/watchlist`, and `DELETE /api/watchlist/{ticker}` from fin-lv6.
- Interfaces: default export `Watchlist`; emits the selected ticker to its parent.
- Depends on: fin-lv6 (API routes).
- Consumed by: fin-a2d (Sidebar), fin-o24 (PriceChart selection), fin-3iv (page object), fin-82q (spec).
- Acceptance:
  - An input with an aria-label for adding a ticker and a submit control that POSTs and refreshes the list.
  - Each row has a remove control that DELETEs and removes the row.
  - Price change triggers a flash class that is removed after the animation.
  - Duplicate add shows no second row.
- Verify: `cd finally/frontend && npm run build`

### fin-3iv: finally/test/pages/watchlist.page.ts
- Scope: Playwright page object for the watchlist UI with locators keyed on data-testid and aria-label values from the frontend-ui spec.
- Architecture: exposes methods to add a ticker, remove a ticker, and read the displayed tickers.
- Interfaces: class `WatchlistPage` with `addTicker(symbol)`, `removeTicker(symbol)`, `tickerRows()`.
- Depends on: fin-06t (locators match rendered attributes).
- Consumed by: fin-82q (`finally/test/specs/watchlist.spec.ts`).
- Acceptance:
  - Locators use only data-testid or aria-label attributes.
  - Methods return Playwright locators or promises, not raw DOM.
- Verify: `cd finally/test && npx tsc --noEmit -p . 2>/dev/null || true` (type-check when the test project is installed)

### fin-82q: finally/test/specs/watchlist.spec.ts
- Scope: Playwright spec that adds and removes a ticker through the UI and verifies the API state via `page.request` against `GET /api/watchlist`.
- Architecture: must not import `finally/test/api/helpers.ts` (owned by testing-release); uses inline Playwright request calls.
- Interfaces: test cases named for add and remove behavior.
- Depends on: fin-3iv (page object), fin-06t (rendered UI).
- Consumed by: none.
- Acceptance:
  - Adds a ticker in the UI, then asserts `GET /api/watchlist` includes it.
  - Removes it in the UI, then asserts the API no longer lists it.
  - Imports no module from `finally/test/api/helpers.ts`.
- Verify: `cd finally/test && npx playwright test specs/watchlist.spec.ts` (requires the running app)

### fin-dkk: finally/test/package.json
- Scope: Test project manifest declaring Playwright and TypeScript dev dependencies and a `test` script.
- Architecture: holds the Playwright config and specs under `finally/test/`.
- Interfaces: `scripts.test` runs Playwright; `devDependencies` includes `@playwright/test` and `typescript`.
- Depends on: `<none>`.
- Consumed by: fin-3iv and fin-82q (test runner).
- Acceptance:
  - Valid JSON with a `test` script and `@playwright/test` in devDependencies.
  - No runtime dependencies that the specs do not use (YAGNI).
- Verify: `cd finally/test && node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"`

## Shared gate

The full phase gate is run once all ten beads are closed: the `qa_verify_command` in the phase profile.

## Future considerations

- Portfolio, chat, and trading UI components belong to later phases and are not planned here.
