# Implementation plan — phase portfolio-visualisation-trading

## Scope

This phase covers only the 10 `required_files` for Portfolio Visualisation & Trading. Each path maps to one existing bead. Beads already exist and are not duplicated. Paths are exact and nested under `finally/`.

## Bead map

### fin-xvk: finally/backend/tests/test_trading_flow.py
- Scope: End-to-end backend trading flow tests: buy and sell market orders, weighted average cost, cash debit and credit, rejection of short selling and insufficient cash, snapshot recorded after each trade.
- Architecture: backend tests section; portfolio engine and routes_portfolio.py.
- Interfaces: exercises POST /api/portfolio/trade and GET /api/portfolio; no new exports.
- Depends on: finally/backend/app/portfolio/engine.py, finally/backend/app/api/routes_portfolio.py.
- Consumed by: none.
- Acceptance: a buy reduces cash and creates a position at the fill price; a second buy updates weighted average cost; a sell beyond holdings is rejected with a validation error; a sell of the full position removes it; each trade produces a snapshot.
- Verify: cd finally/backend && uv run pytest tests/test_trading_flow.py -q

### fin-5cj: finally/test/specs/portfolio.spec.ts
- Scope: Playwright spec for the portfolio view: summary totals, positions table rows, heatmap and P&L chart presence.
- Architecture: E2E harness, portfolio page object.
- Depends on: finally/test/pages/portfolio.page.ts.
- Consumed by: none.
- Acceptance: summary shows cash and total value; positions table lists each held ticker with quantity and unrealized P&L; heatmap and P&L chart render with content.
- Verify: static review only in this phase; browser run is deferred to the testing-release phase.

### fin-7xl: finally/test/pages/portfolio.page.ts
- Scope: Page object exposing locators for PortfolioSummary, PositionsTable, PortfolioHeatmap and PnlChart.
- Architecture: E2E harness page objects.
- Depends on: finally/frontend/components/PortfolioSummary.tsx, finally/frontend/components/PositionsTable.tsx, finally/frontend/components/PortfolioHeatmap.tsx, finally/frontend/components/PnlChart.tsx.
- Consumed by: finally/test/specs/portfolio.spec.ts.
- Acceptance: each locator resolves to the rendered component root; no test logic beyond locators and small read helpers.
- Verify: static review only in this phase.

### fin-8ch: finally/test/pages/trade.page.ts
- Scope: Page object for the trading panel: ticker input, quantity input, buy and sell buttons, error message.
- Architecture: E2E harness page objects.
- Depends on: finally/frontend/components/TradingPanel.tsx.
- Consumed by: finally/test/specs/trading.spec.ts.
- Acceptance: locators target TradingPanel controls; helper fills ticker and quantity and clicks buy or sell.
- Verify: static review only in this phase.

### fin-vh4: finally/test/specs/trading.spec.ts
- Scope: Playwright spec for trading: buy updates positions and cash, sell closes a position, invalid order shows an error.
- Architecture: E2E harness, trade page object.
- Depends on: finally/test/pages/trade.page.ts.
- Consumed by: none.
- Acceptance: a buy adds the ticker to positions; a sell beyond holdings shows the rejection message; cash changes match the trade size.
- Verify: static review only in this phase.

### fin-e4w: finally/frontend/components/PnlChart.tsx
- Scope: Realised and unrealised P&L line chart over snapshots from GET /api/portfolio/history.
- Architecture: frontend components; snapshots every 30s and after each trade.
- Depends on: finally/frontend/components/PortfolioSummary.tsx.
- Consumed by: finally/test/pages/portfolio.page.ts.
- Acceptance: renders one point per snapshot; shows an empty state when no history exists; no fabricated data.
- Verify: cd finally/frontend && npm run build

### fin-3qu: finally/frontend/components/PortfolioHeatmap.tsx
- Scope: Treemap-style heatmap of positions sized by market value and coloured by unrealised P&L percent.
- Architecture: frontend components.
- Depends on: finally/frontend/components/PositionsTable.tsx.
- Consumed by: finally/test/pages/portfolio.page.ts.
- Acceptance: one tile per held position; colour reflects sign of P&L; empty state when no positions.
- Verify: cd finally/frontend && npm run build

### fin-ea7: finally/frontend/components/PortfolioSummary.tsx
- Scope: Summary strip showing total portfolio value, cash, and total P&L from GET /api/portfolio.
- Architecture: frontend components; portfolio engine values.
- Depends on: finally/backend/app/api/routes_portfolio.py.
- Consumed by: finally/frontend/app/page.tsx, finally/test/pages/portfolio.page.ts.
- Acceptance: displays cash and total value with two decimals; total equals cash plus sum of position market values.
- Verify: cd finally/frontend && npm run build

### fin-5zn: finally/frontend/components/PositionsTable.tsx
- Scope: Table of positions with ticker, quantity, average cost, current price, unrealised P&L.
- Architecture: frontend components; weighted average cost from portfolio engine.
- Depends on: finally/frontend/components/PortfolioSummary.tsx.
- Consumed by: finally/frontend/components/PortfolioHeatmap.tsx, finally/test/pages/portfolio.page.ts.
- Acceptance: one row per position; unrealised P&L equals (current minus average cost) times quantity; empty state when no positions.
- Verify: cd finally/frontend && npm run build

### fin-lct: finally/frontend/components/TradingPanel.tsx
- Scope: Market order form with ticker, quantity, buy and sell buttons posting to POST /api/portfolio/trade.
- Architecture: frontend components; market orders only, no fees.
- Depends on: finally/backend/app/api/routes_portfolio.py.
- Consumed by: finally/test/pages/trade.page.ts.
- Acceptance: rejects non-positive quantity client-side; shows server validation errors; refreshes portfolio on success.
- Verify: cd finally/frontend && npm run build

## Ordering

Backend test first (fin-xvk), then frontend components in dependency order (fin-ea7, fin-5zn, fin-3qu, fin-e4w, fin-lct), then page objects (fin-7xl, fin-8ch), then specs (fin-5cj, fin-vh4).

## Future considerations

- Browser execution of the Playwright specs is deferred to the testing-release phase.
