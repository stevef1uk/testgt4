# Implementation plan — watchlist-market-ui

Active phase: `watchlist-market-ui` (Watchlist & Market UI). Depends on `database-portfolio-engine` (already delivered: `finally/backend/app/db/connection.py`, `finally/backend/app/portfolio/repository.py`, `finally/backend/app/api/schemas.py`, `finally/backend/app/market/cache.py`).

Scope: only the 10 `required_files` of this phase. No bead outside this list is created. Later phases (portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release) are out of scope.

Queue order: backend routes first (in progress, shared gate depends on it), then backend tests, then frontend components, then the E2E harness (package manifest, page object, spec). Dependency edges are explicit in each block.

## Bead map

### fin-m08: finally/backend/app/api/routes_watchlist.py
- Scope: FastAPI router for watchlist CRUD. Routes must match the canonical table verbatim: `GET /api/watchlist` (tickers with latest prices), `POST /api/watchlist` (body `{ticker}`), `DELETE /api/watchlist/{ticker}`.
- Architecture: "Watchlist CRUD and portfolio/trade REST routes"; "HTTP + entrypoint integration"; "Requirements / watchlist-market-ui".
- Interfaces: router exported from this module and registered by `finally/backend/app/api/__init__.py` (no other route aliases).
- Depends on: `finally/backend/app/portfolio/repository.py` (watchlist CRUD), `finally/backend/app/api/schemas.py` (`WatchlistItem`, `WatchlistAddRequest`), `finally/backend/app/market/cache.py` (`PriceCache.get`/`all` for latest prices).
- Consumed by: `finally/backend/tests/test_watchlist_api.py`, `finally/frontend/components/Watchlist.tsx` (runtime HTTP), `finally/test/specs/watchlist.spec.ts` (runtime HTTP via inline `page.request`).
- Acceptance:
  - `GET /api/watchlist` returns the 10 seeded tickers (`AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`) with latest price per ticker.
  - `POST /api/watchlist` adds a ticker; a duplicate add returns success without creating a second row.
  - `DELETE /api/watchlist/{ticker}` removes the ticker; unknown ticker returns a 4xx and leaves state unchanged.
  - No additional routes, aliases, or CORS config.
- Verify: `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`

### fin-5g5: finally/backend/tests/test_watchlist_api.py
- Scope: pytest API tests for the watchlist routes.
- Architecture: "Unit tests" section; `test_watchlist_api.py` covers list, add, duplicate handling, remove.
- Interfaces: uses the FastAPI app from `create_app` in `finally/backend/app/main.py` (test client).
- Depends on: `finally/backend/app/api/routes_watchlist.py` (fin-m08).
- Consumed by: phase gate `(cd finally/backend && uv run pytest tests/test_watchlist_api.py -q)`.
- Acceptance:
  - Test list returns seeded tickers with numeric prices.
  - Test add of a new ticker succeeds and appears in list.
  - Test duplicate add does not change row count.
  - Test remove deletes the ticker; a second remove returns 4xx.
- Verify: `cd finally/backend && uv run pytest tests/test_watchlist_api.py -q`

### fin-cto: finally/frontend/components/Header.tsx
- Scope: top header with the `FinAlly` heading, total portfolio value, cash balance, and SSE connection status indicator.
- Architecture: Frontend "Header" module; SPEC acceptance 1 (heading, `$10,000` cash, connection indicator).
- Interfaces: default-exported React component `Header`, mounted by `finally/frontend/app/page.tsx`; uses exact `data-testid`/`aria-label` values from `docs/specs/frontend-ui.md`.
- Depends on: `finally/frontend/package.json`, `finally/frontend/tsconfig.json` (project-foundation).
- Consumed by: `finally/frontend/app/page.tsx` (mount), `finally/test/pages/watchlist.page.ts` (connection indicator locator).
- Acceptance:
  - Renders text `FinAlly`.
  - Shows connection status element with an `aria-label` matching the spec.
  - No placeholder text or hardcoded `$10,000` without a data source.
- Verify: `cd finally/frontend && npm run build`

### fin-a2d: finally/frontend/components/Sidebar.tsx
- Scope: left sidebar container for navigation and the watchlist/market panel slot.
- Architecture: Frontend "Sidebar" module (one of the eleven UI modules in `page.tsx`).
- Interfaces: default-exported React component `Sidebar`; accepts children/props from `page.tsx`; no direct fetch.
- Depends on: `finally/frontend/package.json`, `finally/frontend/app/layout.tsx`.
- Consumed by: `finally/frontend/app/page.tsx`.
- Acceptance:
  - Renders as a sidebar landmark with the spec `data-testid`.
  - Does not render stub text; all children come from props.
- Verify: `cd finally/frontend && npm run build`

### fin-4t0: finally/frontend/components/MarketOverview.tsx
- Scope: market overview panel showing summary stats for the watched tickers.
- Architecture: Frontend "MarketOverview" module; SPEC acceptance 2 (live prices over SSE).
- Interfaces: default-exported React component `MarketOverview`; consumes the price stream from `GET /api/stream/prices` via EventSource.
- Depends on: `finally/backend/app/market/stream.py` (`price_event_stream`, served at `/api/stream/prices`), `finally/frontend/package.json`.
- Consumed by: `finally/frontend/app/page.tsx`; `finally/test/specs/watchlist.spec.ts` (overview assertions via rendered values).
- Acceptance:
  - Renders one row per tracked ticker with a numeric price (not an empty cell).
  - Subscribes to `EventSource` on `/api/stream/prices` and updates on each event.
  - Uses the spec `data-testid` values.
- Verify: `cd finally/frontend && npm run build`

### fin-06t: finally/frontend/components/Watchlist.tsx
- Scope: watchlist table with add/remove controls, live price cells with green/red flash, and progressive sparkline.
- Architecture: Frontend "Watchlist" module; SPEC acceptance 2 and 3 (flash animations, add/remove via UI).
- Interfaces: default-exported React component `Watchlist`; calls `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`.
- Depends on: `finally/backend/app/api/routes_watchlist.py` (fin-m08), `finally/frontend/package.json`.
- Consumed by: `finally/frontend/app/page.tsx`; `finally/test/pages/watchlist.page.ts`; `finally/test/specs/watchlist.spec.ts`.
- Acceptance:
  - Add of a valid ticker issues a real POST and the row appears after refresh of list state.
  - Remove issues DELETE and the row disappears.
  - Price cells use flash classes when the price changes.
- Verify: `cd finally/frontend && npm run build`

### fin-o24: finally/frontend/components/PriceChart.tsx
- Scope: interactive price chart for the selected ticker, built from streamed prices.
- Architecture: Frontend "PriceChart" module; SPEC acceptance 1 (interactive price chart).
- Interfaces: default-exported React component `PriceChart`; accepts a ticker prop; reads from the same SSE stream as MarketOverview.
- Depends on: `finally/backend/app/market/stream.py` (price events), `finally/frontend/package.json`.
- Consumed by: `finally/frontend/app/page.tsx`.
- Acceptance:
  - Renders a chart container with the spec `data-testid`.
  - Shows numeric values from the stream, not placeholder data.
  - Switching the selected ticker changes the rendered series.
- Verify: `cd finally/frontend && npm run build`

### fin-dkk: finally/test/package.json
- Scope: Playwright E2E harness manifest with `@playwright/test` as a dev dependency and an `e2e` script.
- Architecture: "E2E harness files"; Playwright config under `finally/test/`.
- Interfaces: none (manifest only).
- Depends on: none (new package in `finally/test/`).
- Consumed by: `finally/test/pages/watchlist.page.ts`, `finally/test/specs/watchlist.spec.ts`.
- Acceptance:
  - Declares `@playwright/test` as a dev dependency.
  - Does not add extra runtime dependencies not required by SPEC.
- Verify: `cd finally/test && npm install --ignore-scripts && test -f package.json`

### fin-3iv: finally/test/pages/watchlist.page.ts
- Scope: Playwright page object for the watchlist UI.
- Architecture: "Page objects" list; locators keyed on `data-testid` and `aria-label` from the frontend spec.
- Interfaces: exported class `WatchlistPage` with locators for the watchlist table, add input, add button, and remove controls.
- Depends on: `finally/test/package.json` (fin-dkk), `finally/frontend/components/Watchlist.tsx` (fin-06t) for selector values.
- Consumed by: `finally/test/specs/watchlist.spec.ts`.
- Acceptance:
  - Locators use only spec `data-testid` / `aria-label` values (no CSS class selectors).
  - Methods perform real clicks/types, not static reads.
- Verify: `cd finally/test && npm install --ignore-scripts && test -f pages/watchlist.page.ts`

### fin-82q: finally/test/specs/watchlist.spec.ts
- Scope: Playwright spec for watchlist add and remove through the UI, verified against the API.
- Architecture: "Specs" list; `watchlist.spec.ts` adds and removes a ticker through the UI and verifies API state via inline `page.request` calls against `GET /api/watchlist`.
- Interfaces: test cases only; uses `WatchlistPage` from `finally/test/pages/watchlist.page.ts` and Playwright's built-in `page.request`. No shared API helper module is imported in this phase.
- Depends on: `finally/test/pages/watchlist.page.ts` (fin-3iv), `finally/test/package.json` (fin-dkk), `finally/backend/app/api/routes_watchlist.py` (fin-m08).
- Consumed by: `testing-release` Chromium gate.
- Acceptance:
  - Adds a ticker via the UI, then asserts `GET /api/watchlist` (via `page.request`) includes it.
  - Removes the ticker via the UI, then asserts the API no longer lists it.
  - Assertions check rendered values or API state changes, not only element presence.
- Verify: `cd finally/test && npm install --ignore-scripts && test -f specs/watchlist.spec.ts`

## Acceptance (phase gate)

- `test -f` for all 10 paths above, plus `(cd finally/backend && uv run pytest tests/test_watchlist_api.py -q)` and `(cd finally/frontend && npm run build)`, must pass.
- No file outside `required_files` is created in this phase.

## Future considerations

- Price flash and sparkline behaviour are verified by the Playwright specs in later phases; component unit tests are not planned for these files.
