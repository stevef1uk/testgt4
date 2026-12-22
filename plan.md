# Implementation plan — phase portfolio-visualisation-trading

## Scope

This phase covers only the 10 `required_files` for Portfolio Visualisation & Trading. Each path maps to one existing bead (all beads already exist; no duplicates were created). Paths are exact and nested under `finally/`. Execution order: components first (dependencies), then page objects, then specs, with the backend trading-flow test last. Phase gate: pytest for `test_portfolio_api.py` and `test_trading_flow.py`, plus `npm run build` in `finally/frontend`.

## Bead map

### fin-e4w: finally/frontend/components/PnlChart.tsx
- Scope: P&L line chart of total portfolio value over time, fed by snapshots from the portfolio API.
- Architecture: frontend components section; PnlChart listed in the Frontend composition (Header through ChatAssistant).
- Interfaces: default-exported React component `PnlChart`; consumes snapshot series from GET /api/portfolio/history.
- Depends on: <none>
- Consumed by: finally/test/pages/portfolio.page.ts
- Acceptance: renders one data point per snapshot in order; shows an empty-state message when no snapshots exist; no hardcoded sample data.
- Verify: cd finally/frontend && npm run build

### fin-3qu: finally/frontend/components/PortfolioHeatmap.tsx
- Scope: Heatmap of current position weights by ticker, sized by market value of each holding.
- Architecture: frontend components section; PortfolioHeatmap in the Frontend composition.
- Interfaces: default-exported React component `PortfolioHeatmap`; reads positions and live prices from shared state.
- Depends on: <none>
- Consumed by: finally/test/pages/portfolio.page.ts
- Acceptance: each held ticker appears once with a cell sized by its share of total value; cash is shown as its own weight; renders without error when the portfolio is empty.
- Verify: cd finally/frontend && npm run build

### fin-ea7: finally/frontend/components/PortfolioSummary.tsx
- Scope: Summary strip showing total portfolio value, cash balance, and unrealized P&L.
- Architecture: frontend components section; PortfolioSummary in the Frontend composition.
- Interfaces: default-exported React component `PortfolioSummary`; reads GET /api/portfolio.
- Depends on: <none>
- Consumed by: finally/test/pages/portfolio.page.ts
- Acceptance: total value equals cash plus sum of position market values; cash matches the API value exactly; updates when live prices change.
- Verify: cd finally/frontend && npm run build

### fin-5zn: finally/frontend/components/PositionsTable.tsx
- Scope: Table of open positions with ticker, quantity, average cost, current price, and unrealized P&L.
- Architecture: frontend components section; PositionsTable in the Frontend composition.
- Interfaces: default-exported React component `PositionsTable`; reads GET /api/portfolio positions.
- Depends on: <none>
- Consumed by: finally/test/pages/portfolio.page.ts
- Acceptance: one row per held ticker; unrealized P&L equals (current price minus average cost) times quantity; empty state shown when there are no positions.
- Verify: cd finally/frontend && npm run build

### fin-lct: finally/frontend/components/TradingPanel.tsx
- Scope: Market-order form with ticker, quantity, buy and sell buttons, and an error message area.
- Architecture: frontend components section; TradingPanel in the Frontend composition.
- Interfaces: default-exported React component `TradingPanel`; posts to POST /api/portfolio/trade.
- Depends on: <none>
- Consumed by: finally/test/pages/trade.page.ts
- Acceptance: market orders only (no price field); a rejected trade shows the server error message; a successful trade refreshes positions and cash.
- Verify: cd finally/frontend && npm run build

### fin-7xl: finally/test/pages/portfolio.page.ts
- Scope: Page object exposing locators for PortfolioSummary, PositionsTable, PortfolioHeatmap, and PnlChart.
- Architecture: E2E harness page objects (testing-and-e2e spec).
- Interfaces: class `PortfolioPage` with getters for each component root and small read helpers.
- Depends on: finally/frontend/components/PortfolioSummary.tsx, finally/frontend/components/PositionsTable.tsx, finally/frontend/components/PortfolioHeatmap.tsx, finally/frontend/components/PnlChart.tsx
- Consumed by: finally/test/specs/portfolio.spec.ts
- Acceptance: each locator resolves to the rendered component root; no assertions inside the page object.
- Verify: static review only in this phase; browser run is deferred to the testing-release phase.

### fin-8ch: finally/test/pages/trade.page.ts
- Scope: Page object for the trading panel: ticker input, quantity input, buy and sell buttons, error message.
- Architecture: E2E harness page objects.
- Interfaces: class `TradePage` with `placeOrder(ticker, quantity, side)` and an error-message getter.
- Depends on: finally/frontend/components/TradingPanel.tsx
- Consumed by: finally/test/specs/trading.spec.ts
- Acceptance: locators target TradingPanel controls; helper fills ticker and quantity and clicks buy or sell.
- Verify: static review only in this phase.

### fin-vh4: finally/test/specs/trading.spec.ts
- Scope: Playwright spec for buy and sell flows through the trading panel.
- Architecture: E2E test specs; trade page object.
- Interfaces: test cases only; no exports.
- Depends on: finally/test/pages/trade.page.ts
- Consumed by: <none>
- Acceptance: buying a ticker shows it in positions; selling more than held shows the rejection message; cash decreases after a buy.
- Verify: static review only in this phase; browser run is deferred to the testing-release phase.

### fin-5cj: finally/test/specs/portfolio.spec.ts
- Scope: Playwright spec for the portfolio view: summary totals, positions rows, heatmap and P&L chart presence.
- Architecture: E2E test specs; portfolio page object.
- Interfaces: test cases only; no exports.
- Depends on: finally/test/pages/portfolio.page.ts
- Consumed by: <none>
- Acceptance: summary shows cash and total value; positions table lists each held ticker with quantity and unrealized P&L; heatmap and P&L chart render with content.
- Verify: static review only in this phase; browser run is deferred to the testing-release phase.

### fin-xvk: finally/backend/tests/test_trading_flow.py
- Scope: Backend trading-flow tests: market buy and sell, weighted average cost, cash debit and credit, rejection of short selling and insufficient cash, snapshot after each trade.
- Architecture: backend tests section; portfolio engine and routes_portfolio.py.
- Interfaces: exercises POST /api/portfolio/trade and GET /api/portfolio; no new exports.
- Depends on: <none> in this phase (engine and routes are owned by the backend phase and are exercised, not redefined here).
- Consumed by: <none>
- Acceptance: a buy reduces cash and creates a position at the fill price; a second buy updates weighted average cost; a sell beyond holdings is rejected with a validation error; a sell of the full position removes it; each trade produces a snapshot.
- Verify: cd finally/backend && uv run pytest tests/test_portfolio_api.py tests/test_trading_flow.py -q

## Future considerations

- Browser execution of the Playwright specs is deferred to the testing-release phase; this phase only reviews them statically.

## Phase verification

Owner map (existing beads, confirmed by planner scope check): PortfolioSummary.tsx → fin-ea7, TradingPanel.tsx → fin-lct, PositionsTable.tsx → fin-5zn, PnlChart.tsx → fin-e4w, PortfolioHeatmap.tsx → fin-3qu, test_trading_flow.py → fin-xvk, trade.page.ts → fin-8ch, portfolio.page.ts → fin-7xl, trading.spec.ts → fin-vh4, portfolio.spec.ts → fin-5cj.

Active-phase verify command (run from town root, all checks must pass):

```
test -f finally/frontend/components/PortfolioSummary.tsx && test -f finally/frontend/components/TradingPanel.tsx && test -f finally/frontend/components/PositionsTable.tsx && test -f finally/frontend/components/PnlChart.tsx && test -f finally/frontend/components/PortfolioHeatmap.tsx && test -f finally/backend/tests/test_trading_flow.py && test -f finally/test/pages/trade.page.ts && test -f finally/test/pages/portfolio.page.ts && test -f finally/test/specs/trading.spec.ts && test -f finally/test/specs/portfolio.spec.ts && (cd finally/backend && uv run pytest tests/test_portfolio_api.py tests/test_trading_flow.py -q) && (cd finally/frontend && npm run build)
