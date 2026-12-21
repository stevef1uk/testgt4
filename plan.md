# Implementation plan: portfolio-visualisation-trading

Active phase: `portfolio-visualisation-trading` (Portfolio Visualisation & Trading).
Scope: the 10 `required_files` of this phase only. Later phases (ai-trading-assistant, application-polish, testing-release) are out of scope.

## Phase verification gate

The phase is complete only when this shared gate passes from the town root:

```
test -f finally/frontend/components/PortfolioSummary.tsx && test -f finally/frontend/components/TradingPanel.tsx && test -f finally/frontend/components/PositionsTable.tsx && test -f finally/frontend/components/PnlChart.tsx && test -f finally/frontend/components/PortfolioHeatmap.tsx && test -f finally/backend/tests/test_trading_flow.py && test -f finally/test/pages/trade.page.ts && test -f finally/test/pages/portfolio.page.ts && test -f finally/test/specs/trading.spec.ts && test -f finally/test/specs/portfolio.spec.ts && (cd finally/backend && uv run pytest tests/test_portfolio_api.py tests/test_trading_flow.py -q) && (cd finally/frontend && npm run build)
```

Playwright specs for this phase are verified by file presence and content checks only. Full `npx playwright test --project=chromium` execution needs `finally/test/playwright.config.ts`, which belongs to the later `testing-release` phase, so it is deferred there.

## Ordering rationale

Unresolved debt comes first. Frontend components come before backend trading-flow tests, which come before page objects, which come before specs that drive them. Components are ordered by their dependency on the shared portfolio data shape. No already-green artifacts exist in this phase.

## Bead map

### fin-ea7: finally/frontend/components/PortfolioSummary.tsx
- Scope: render total equity, cash, and unrealized P&L inside a card panel (`bg-slate-900/90`, `border border-slate-800`, `rounded-xl`).
- Architecture: frontend-ui spec §2 item 4; architecture.md "Portfolio Visualisation & Trading" phase.
- Interfaces: default-exported React component fed by the portfolio response from `GET /api/portfolio` (`cash_balance`, `total_value`, `unrealized_pnl`).
- Depends on: `<none>` within this phase (consumes the existing API from database-portfolio-engine).
- Consumed by: `finally/frontend/app/page.tsx` (application-polish phase).
- Acceptance:
  - Root element has `data-testid="portfolio-summary"`.
  - Renders the cash figure as a `$`-prefixed value with thousands separators (for example `$10,000.00` on a fresh seed).
  - Renders unrealized P&L with a sign and a green or red tint according to its value.
  - Does not render a placeholder or static text in place of live values.
- Verify: `cd finally/frontend && npm run build`

### fin-lct: finally/frontend/components/TradingPanel.tsx
- Scope: ticker input, quantity input, quick-select buttons (`1`, `5`, `10`, `50`), Buy and Sell buttons, and inline confirmation or error text. Market orders only, no confirmation dialog.
- Architecture: frontend-ui spec §2 item 5.
- Interfaces: `data-testid="trading-panel"` root; POSTs `{ticker, quantity, side}` to `POST /api/portfolio/trade`.
- Depends on: `finally/frontend/components/PortfolioSummary.tsx` (shares the portfolio refresh callback signature).
- Consumed by: `finally/frontend/app/page.tsx` (application-polish); `finally/test/pages/trade.page.ts`.
- Acceptance:
  - Clicking a watchlist ticker populates the ticker input (selection is passed in as a prop or context, not re-typed).
  - Quick-select buttons set the quantity input to 1, 5, 10, and 50.
  - A successful trade shows an inline confirmation naming side, quantity, and ticker.
  - A rejected trade (4xx) shows the server error inline and leaves the quantity input unchanged.
- Verify: `cd finally/frontend && npm run build`

### fin-5zn: finally/frontend/components/PositionsTable.tsx
- Scope: table of open positions.
- Architecture: frontend-ui spec §2 item 4.
- Interfaces: `data-testid="positions-table"`; columns ticker, quantity, avg cost, current price, unrealized P&L, % change.
- Depends on: `finally/frontend/components/PortfolioSummary.tsx`.
- Consumed by: `finally/frontend/app/page.tsx` (application-polish); `finally/test/specs/portfolio.spec.ts`.
- Acceptance:
  - One row per position returned by `GET /api/portfolio`.
  - Average cost and current price are rendered with two decimals and a `$` prefix.
  - An empty portfolio renders no position rows (zero data rows, not a placeholder row).
- Verify: `cd finally/frontend && npm run build`

### fin-e4w: finally/frontend/components/PnlChart.tsx
- Scope: line chart of total portfolio value over time.
- Architecture: frontend-ui spec §2 item 4; `GET /api/portfolio/history` as the data source.
- Interfaces: `data-testid="pnl-chart"`; canvas or SVG chart (Lightweight Charts or Recharts per frontend-ui §3).
- Depends on: `finally/frontend/components/PortfolioSummary.tsx`.
- Consumed by: `finally/frontend/app/page.tsx` (application-polish); `finally/test/specs/portfolio.spec.ts`.
- Acceptance:
  - Fetches `/api/portfolio/history` and plots the returned snapshot values in order.
  - Renders the chart container with a non-zero size when at least two snapshots exist.
  - Renders a non-empty state (not blank) on a fresh seed with a single snapshot.
- Verify: `cd finally/frontend && npm run build`

### fin-3qu: finally/frontend/components/PortfolioHeatmap.tsx
- Scope: treemap of positions, sized by portfolio weight and colored by P&L.
- Architecture: frontend-ui spec §2 item 4.
- Interfaces: `data-testid="portfolio-heatmap"`; one rectangle per position.
- Depends on: `finally/frontend/components/PositionsTable.tsx` (same position data shape).
- Consumed by: `finally/frontend/app/page.tsx` (application-polish); `finally/test/specs/portfolio.spec.ts`.
- Acceptance:
  - Rectangle area is proportional to position market value.
  - Profitable positions use a green tint; losing positions use a red tint.
  - No rectangles are rendered when there are no positions.
- Verify: `cd finally/frontend && npm run build`

### fin-xvk: finally/backend/tests/test_trading_flow.py
- Scope: backend end-to-end trading flow through the API: buy, sell, rejection, and snapshot recording.
- Architecture: testing-and-e2e §1 (`test_trading_flow.py`), architecture "Unit tests".
- Interfaces: pytest module using the app from `finally/backend/app/main.py` (`create_app`) and the routes in `finally/backend/app/api/routes_portfolio.py`.
- Depends on: `finally/backend/app/portfolio/engine.py`, `finally/backend/app/portfolio/repository.py`, `finally/backend/app/api/routes_portfolio.py` (database-portfolio-engine, already complete).
- Consumed by: `finally/backend/tests/test_api.py` (testing-release).
- Acceptance:
  - A buy reduces cash by quantity × price and creates a position with the correct weighted average cost.
  - A sell reduces the position quantity and increases cash by quantity × price.
  - Selling more than owned returns 4xx and leaves state unchanged.
  - Buying with insufficient cash returns 4xx and leaves state unchanged.
  - A snapshot is recorded after each successful trade (`GET /api/portfolio/history` grows by one).
- Verify: `cd finally/backend && uv run pytest tests/test_trading_flow.py -q`

### fin-8ch: finally/test/pages/trade.page.ts
- Scope: Playwright page object for the trading panel.
- Architecture: testing-and-e2e §2 (Page Objects); architecture E2E section.
- Interfaces: `class TradePage` exposing role and label locators for ticker input, quantity input, Buy, Sell, and the inline message area.
- Depends on: `finally/frontend/components/TradingPanel.tsx`.
- Consumed by: `finally/test/specs/trading.spec.ts`.
- Acceptance:
  - Locators use `getByRole`, `getByLabel`, or `getByTestId`; no raw CSS selectors.
  - Exposes methods to buy and sell a given ticker and quantity, and to read the inline message text.
- Verify: `cd finally/test && npx tsc --noEmit pages/trade.page.ts`

### fin-7xl: finally/test/pages/portfolio.page.ts
- Scope: Playwright page object for the portfolio views.
- Architecture: testing-and-e2e §2.
- Interfaces: `class PortfolioPage` exposing locators for `portfolio-summary`, `positions-table`, `portfolio-heatmap`, and `pnl-chart`.
- Depends on: `finally/frontend/components/PortfolioSummary.tsx`, `finally/frontend/components/PositionsTable.tsx`, `finally/frontend/components/PortfolioHeatmap.tsx`, `finally/frontend/components/PnlChart.tsx`.
- Consumed by: `finally/test/specs/portfolio.spec.ts`.
- Acceptance:
  - Locators use `getByTestId`; no raw CSS selectors.
  - Exposes methods that read the summary total value and count the positions table rows.
- Verify: `cd finally/test && npx tsc --noEmit pages/portfolio.page.ts`

### fin-vh4: finally/test/specs/trading.spec.ts
- Scope: Playwright spec for the buy and sell workflow in the browser.
- Architecture: testing-and-e2e §3 "Trading".
- Interfaces: file-level `describe` from `@playwright/test` (never `test.describe` inside a test body) using `TradePage`.
- Depends on: `finally/test/pages/trade.page.ts`.
- Consumed by: `finally/test/e2e.spec.ts` (testing-release).
- Grouping: file-level `describe` blocks only; no `test.describe()` call inside a test body, so the Playwright runner accepts the file.
- Acceptance:
  - Buying 10 AAPL decreases the cash balance by 10 × price and shows a position row with quantity 10.
  - Selling 5 AAPL increases cash and reduces the position quantity to 5.
  - Buying 999999 shows an error and leaves cash unchanged.
  - Selling 999999 shows an error and leaves the position unchanged.
  - Assertions check rendered `$` values and quantities, not only element visibility.
- Verify: `test -f finally/test/specs/trading.spec.ts && grep -q "TradePage" finally/test/specs/trading.spec.ts && grep -q "999999" finally/test/specs/trading.spec.ts` (full Playwright execution deferred to testing-release, which adds `playwright.config.ts`)

### fin-5cj: finally/test/specs/portfolio.spec.ts
- Scope: Playwright spec for the portfolio views.
- Architecture: testing-and-e2e §3 "Portfolio".
- Interfaces: file-level `describe` from `@playwright/test` (never `test.describe` inside a test body) using `PortfolioPage` and `TradePage`.
- Depends on: `finally/test/pages/portfolio.page.ts`, `finally/test/pages/trade.page.ts`.
- Consumed by: `finally/test/e2e.spec.ts` (testing-release).
- Grouping: file-level `describe` blocks only; no `test.describe()` call inside a test body, so the Playwright runner accepts the file.
- Acceptance:
  - After buying AAPL, the positions table shows the ticker, quantity, and average cost.
  - The heatmap contains at least one rectangle after a buy.
  - The P&L chart renders with data points after at least two trades.
  - On a fresh start the summary shows `$10,000` total value and no position rows.
- Verify: `test -f finally/test/specs/portfolio.spec.ts && grep -q "PortfolioPage" finally/test/specs/portfolio.spec.ts && grep -q "portfolio-heatmap" finally/test/specs/portfolio.spec.ts` (full Playwright execution deferred to testing-release, which adds `playwright.config.ts`)

## Future considerations
- Full Playwright execution for `trading.spec.ts` and `portfolio.spec.ts` (`npx playwright test --project=chromium`) belongs to the `testing-release` phase, once `finally/test/playwright.config.ts` exists.
- Chat-driven trades and the composed page belong to later phases.
