# Implementation plan

Phase: watchlist-market-ui (Watchlist & Market UI). Only the 10 required paths for this phase are in scope. Bead IDs below come from `bd list --status=open --flat --limit=0 in this session.

## Execution order

Unresolved work runs first, then already-green beads.

1. fin-dkk (test manifest, `finally/test/package.json`) — in progress, no dependencies. Must land first so Playwright has a manifest.
2. fin-3iv (page object, `finally/test/pages/watchlist.page.ts`) — open, depends on fin-dkk and fin-06t.
3. fin-82q (spec, `finally/test/specs/watchlist.spec.ts`) — open, depends on fin-dkk, fin-3iv, and fin-06t.
4. Closed beads (fin-lv6, fin-5g5, fin-cto, fin-a2d, fin-4t0, fin-06t, fin-o24) — already green, listed last with their dependency edges for reference.

## Bead map

### fin-dkk: finally/test/package.json
- Scope: Test project manifest declaring the Playwright and TypeScript dev dependencies and a `test` script.
- Architecture: holds the Playwright config and specs under `finally/test/`.
- Interfaces: `scripts.test` runs Playwright; `devDependencies` includes `@playwright/test` and `typescript`.
- Depends on: <none>
- Consumed by: fin-3iv, fin-82q (the Playwright runner needs this manifest before any spec runs).
- Acceptance:
  - Valid JSON with a `test` script and `@playwright/test` in devDependencies.
  - No runtime dependencies that the specs do not use (YAGNI).
- Verify: `cd finally/test && node -e "JSON.parse(require('fs').readFileSync('package.json','utf8'))"`

### fin-3iv: finally/test/pages/watchlist.page.ts
- Scope: Playwright page object for the watchlist UI, with locators keyed on data-testid and aria-label values from the frontend-ui spec.
- Architecture: exposes methods to add a ticker, remove a ticker, and read the displayed tickers.
- Interfaces: class `WatchlistPage` with `addTicker(symbol)`, `removeTicker(symbol)`, `tickerRows()`.
- Depends on: fin-dkk (test manifest), fin-06t (locators match rendered attributes).
- Consumed by: fin-82q.
- Acceptance:
  - Declares `export class WatchlistPage` in this file.
  - Locators use only data-testid or aria-label attributes.
  - Methods return Playwright locators or promises, not raw DOM.
  - No dependency on a tsconfig.json; this phase does not define one.
- Verify: `test -f finally/test/pages/watchlist.page.ts && grep -q "export class WatchlistPage" finally/test/pages/watchlist.page.ts`

### fin-82q: finally/test/specs/watchlist.spec.ts
- Scope: Playwright spec that adds and removes a ticker through the UI and verifies API state via `page.request` against `GET /api/watchlist`.
- Architecture: must not import `finally/test/api/helpers.ts` (owned by testing-release); uses inline Playwright request calls.
- Interfaces: test cases named for add and remove behavior.
- Depends on: fin-dkk (manifest and runner), fin-3iv (page object), fin-06t (rendered UI).
- Consumed by: none.
- Acceptance:
  - Adds a ticker in the UI, then asserts `GET /api/watchlist` includes it.
  - Removes it in the UI, then asserts the API no longer lists it.
  - Imports no module from `finally/test/api/helpers.ts`.
- Verify: `cd finally/test && npx playwright test specs/watchlist.spec.ts` (requires the running app)

### fin-lv6: finally/backend/app/api/routes_watchlist.py
- Scope: Watchlist router with `GET /api/watchlist`, `POST /api/watchlist` (body `{ticker}`), and `DELETE /api/watchlist/{ticker}`, per the SPEC Watchlist section and architecture.md.
- Architecture: uses repository functions for persistence; schemas `WatchlistItem` and `WatchlistAddRequest` come from `finally/backend/app/api/schemas.py`.
- Interfaces: router exposing the three routes above; GET returns current tickers with latest prices from the price cache.
- Depends on: <none> (closed; green).
- Consumed by: fin-5g5, fin-06t.
- Acceptance:
  - GET returns the ten seeded tickers with a price field for each.
  - POST adds a ticker; a duplicate POST does not create a second row.
  - DELETE removes the ticker; a missing ticker returns 4xx, not 500.
- Verify: `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`

### fin-5g5: finally/backend/tests/test_watchlist_api.py
- Scope: pytest coverage of the watchlist API: list, add, duplicate handling, remove.
- Architecture: tests call the routes via the FastAPI test client against `finally/backend/app/db/schema.sql`.
- Interfaces: test functions named by behavior, for example `test_list_returns_seeded_tickers`, `test_add_duplicate_no_second_row`, `test_remove_ticker`.
- Depends on: fin-lv6 (closed; green).
- Consumed by: none.
- Acceptance:
  - Asserts the seeded watchlist count and that each entry has a price.
  - Asserts that adding an existing ticker leaves the row count unchanged.
  - No `assert True` tests and no import-only tests.
- Verify: `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`

### fin-cto: finally/frontend/components/Header.tsx
- Scope: Header bar showing the `FinAlly` heading, portfolio cash, and the SSE connection indicator (frontend-ui spec).
- Architecture: rendered by `finally/frontend/app/page.tsx`; cash value comes from the portfolio API.
- Interfaces: default export `Header`; exposes data-testid and aria-label values from the frontend-ui spec.
- Depends on: <none>.
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders the `FinAlly` heading and a connection status element.
  - Not a stub; no placeholder text.
- Verify: `cd finally/frontend && npm run build`

### fin-a2d: finally/frontend/components/Sidebar.tsx
- Scope: Sidebar container that hosts the watchlist and navigation chrome per the frontend-ui spec.
- Architecture: composed by the page; contains no business logic.
- Interfaces: default export `Sidebar` accepting children or slot props.
- Depends on: fin-06t (mounts Watchlist inside it).
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders the watchlist region and a control that can toggle or select within the sidebar.
  - Has real client-side behavior, not only static markup.
- Verify: `cd finally/frontend && npm run build`

### fin-4t0: finally/frontend/components/MarketOverview.tsx
- Scope: Market overview panel showing the ten tickers with latest price and change, fed by `GET /api/stream/prices`.
- Architecture: reads prices from the shared price stream; no direct calls to market providers.
- Interfaces: default export `MarketOverview`.
- Depends on: <none> (stream route delivered by core-market-infrastructure).
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders one row per ticker with a price cell.
  - Updates the displayed price when a new stream event arrives.
- Verify: `cd finally/frontend && npm run build`

### fin-06t: finally/frontend/components/Watchlist.tsx
- Scope: Watchlist panel listing tickers with latest prices, a flash on price change, an add-ticker input, and a remove control per row.
- Architecture: calls `GET /api/watchlist`, `POST /api/watchlist`, and `DELETE /api/watchlist/{ticker}` from fin-lv6.
- Interfaces: default export `Watchlist`; emits the selected ticker to its parent.
- Depends on: fin-lv6 (closed; green).
- Consumed by: fin-a2d, fin-o24, fin-3iv, fin-82q.
- Acceptance:
  - Input with an aria-label for adding a ticker and a submit control that POSTs and refreshes the list.
  - Each row has a remove control that DELETEs and removes the row.
  - Duplicate add shows no second row.
- Verify: `cd finally/frontend && npm run build`

### fin-o24: finally/frontend/components/PriceChart.tsx
- Scope: Price chart for the selected ticker, using prices accumulated from the stream during the session.
- Architecture: selection state comes from the watchlist selection; chart data is client-side.
- Interfaces: default export `PriceChart` taking a `ticker` prop.
- Depends on: fin-06t (selection prop contract).
- Consumed by: page composition (later phase).
- Acceptance:
  - Renders a chart container with a data-testid from the frontend-ui spec.
  - Changes the displayed series when the `ticker` prop changes.
- Verify: `cd finally/frontend && npm run build`

## Shared gate

The phase gate runs once all ten beads are closed: `test -f` for every required path, `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`, and `cd finally/frontend && npm run build`.

## Future considerations

- Portfolio, chat, and trading UI components belong to later phases and are not planned here.
