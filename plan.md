# Implementation plan: portfolio-visualisation-trading

Active phase: portfolio-visualisation-trading (Portfolio Visualisation & Trading).
Scope: exactly the 10 required_files of this phase. Later phases are out of scope and deferred.

## Bead register

Real bead IDs from the rig bead list. Each active-phase path has exactly one implement bead. All 10 are closed because their files already exist with validated content, so planning does not reopen finished work. No open or in_progress beads exist for this phase, so no new beads are needed.

- fin-ea7: finally/frontend/components/PortfolioSummary.tsx (closed, validated)
- fin-lct: finally/frontend/components/TradingPanel.tsx (closed, validated)
- fin-5zn: finally/frontend/components/PositionsTable.tsx (closed, validated)
- fin-e4w: finally/frontend/components/PnlChart.tsx (closed, validated)
- fin-3qu: finally/frontend/components/PortfolioHeatmap.tsx (closed, validated)
- fin-xvk: finally/backend/tests/test_trading_flow.py (closed, validated)
- fin-8ch: finally/test/pages/trade.page.ts (closed, validated)
- fin-7xl: finally/test/pages/portfolio.page.ts (closed, validated)
- fin-vh4: finally/test/specs/trading.spec.ts (closed, validated)
- fin-5cj: finally/test/specs/portfolio.spec.ts (closed, validated)

If a file goes missing or becomes a stub, the planning sync reopens its existing bead.

## Phase verification gate

The phase is complete only when this shared gate passes from the town root:

test -f finally/frontend/components/PortfolioSummary.tsx && test -f finally/frontend/components/TradingPanel.tsx && test -f finally/frontend/components/PositionsTable.tsx && test -f finally/frontend/components/PnlChart.tsx && test -f finally/frontend/components/PortfolioHeatmap.tsx && test -f finally/backend/tests/test_trading_flow.py && test -f finally/test/pages/trade.page.ts && test -f finally/test/pages/portfolio.page.ts && test -f finally/test/specs/trading.spec.ts && test -f finally/test/specs/portfolio.spec.ts && (cd finally/backend && uv run pytest tests/test_portfolio_api.py tests/test_trading_flow.py -q) && (cd finally/frontend && npm run build)

Full Playwright execution needs finally/test/playwright.config.ts, which belongs to testing-release. Until then the two specs are verified by file presence and content grep.

## Ordering rationale

PortfolioSummary has no in-phase dependency, so it comes first. TradingPanel, PositionsTable and PnlChart depend on its data shape and refresh callback. PortfolioHeatmap reads the same position shape as PositionsTable. Backend trading-flow tests come next, then the page objects, then the specs that drive them. All 10 beads are closed, so nothing unresolved is scheduled first.

## Bead map

### fin-ea7: finally/frontend/components/PortfolioSummary.tsx
- Scope: total equity, cash, and unrealized P&L in a card (bg-slate-900/90, border border-slate-800, rounded-xl).
- Architecture: frontend-ui spec section 2 item 4; architecture.md phase portfolio-visualisation-trading.
- Interfaces: default-exported component fed by GET /api/portfolio (cash_balance, total_value, unrealized_pnl).
- Depends on: none within this phase.
- Consumed by: finally/frontend/components/TradingPanel.tsx, finally/frontend/components/PnlChart.tsx, finally/test/pages/portfolio.page.ts.
- Acceptance:
  - Root element has data-testid="portfolio-summary".
  - Cash renders with a $ prefix and thousands separators ($10,000.00 on a fresh seed).
  - Unrealized P&L shows a sign and a green or red tint by value.
  - No static placeholder text in place of live values.
- Verify: cd finally/frontend && npm run build

### fin-lct: finally/frontend/components/TradingPanel.tsx
- Scope: ticker input, quantity input, quick-select buttons (1, 5, 10, 50), Buy and Sell, inline confirmation or error. Market orders only.
- Architecture: frontend-ui spec section 2 item 5.
- Interfaces: root data-testid="trading-panel"; POSTs {ticker, quantity, side} to POST /api/portfolio/trade; status text in data-testid="trade-status".
- Depends on: finally/frontend/components/PortfolioSummary.tsx (shared refresh callback).
- Consumed by: finally/test/pages/trade.page.ts, finally/test/specs/trading.spec.ts.
- Acceptance:
  - Clicking a watchlist ticker populates the ticker input.
  - Quick-select buttons set quantity to 1, 5, 10, and 50.
  - A successful trade shows an inline confirmation naming side, quantity, and ticker.
  - A rejected trade (4xx) shows the server error inline and leaves quantity unchanged.
- Verify: cd finally/frontend && npm run build

### fin-5zn: finally/frontend/components/PositionsTable.tsx
- Scope: open positions table.
- Architecture: frontend-ui spec section 2 item 4.
- Interfaces: root data-testid="positions-table"; columns ticker, quantity, avg cost, current price, unrealized P&L, percent change.
- Depends on: finally/frontend/components/PortfolioSummary.tsx.
- Consumed by: finally/frontend/components/PortfolioHeatmap.tsx, finally/test/pages/portfolio.page.ts.
- Acceptance:
  - One data row per position from GET /api/portfolio.
  - Average cost and current price render with two decimals and a $ prefix.
  - An empty portfolio renders zero data rows, not a placeholder row.
- Verify: cd finally/frontend && npm run build

### fin-e4w: finally/frontend/components/PnlChart.tsx
- Scope: line chart of total portfolio value over time.
- Architecture: frontend-ui spec section 2 item 4; GET /api/portfolio/history is the data source.
- Interfaces: root data-testid="pnl-chart"; canvas or SVG per frontend-ui section 3.
- Depends on: finally/frontend/components/PortfolioSummary.tsx.
- Consumed by: finally/test/pages/portfolio.page.ts, finally/test/specs/portfolio.spec.ts.
- Acceptance:
  - Fetches /api/portfolio/history and plots snapshot values in order.
  - The container has non-zero size when at least two snapshots exist.
  - A fresh seed with one snapshot renders a non-blank state.
- Verify: cd finally/frontend && npm run build

### fin-3qu: finally/frontend/components/PortfolioHeatmap.tsx
- Scope: treemap of positions, sized by market value, colored by P&L.
- Architecture: frontend-ui spec section 2 item 4.
- Interfaces: root data-testid="portfolio-heatmap"; one rectangle per position.
- Depends on: finally/frontend/components/PositionsTable.tsx (same position shape).
- Consumed by: finally/test/pages/portfolio.page.ts, finally/test/specs/portfolio.spec.ts.
- Acceptance:
  - Rectangle area is proportional to position market value.
  - Profitable positions are green-tinted; losing positions are red-tinted.
  - No rectangles render when there are no positions.
- Verify: cd finally/frontend && npm run build

### fin-xvk: finally/backend/tests/test_trading_flow.py
- Scope: backend trading flow through the API: buy, sell, rejection, snapshot recording.
- Architecture: testing-and-e2e section 1; architecture.md Unit tests.
- Interfaces: pytest module using create_app from finally/backend/app/main.py and routes in finally/backend/app/api/routes_portfolio.py.
- Depends on: finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/repository.py, finally/backend/app/api/routes_portfolio.py (database-portfolio-engine, complete).
- Consumed by: finally/backend/tests/test_api.py (testing-release).
- Acceptance:
  - A buy reduces cash by quantity times price and creates a position with weighted average cost.
  - A sell reduces quantity and increases cash by quantity times price.
  - Selling more than owned returns 4xx and leaves state unchanged.
  - Buying with insufficient cash returns 4xx and leaves state unchanged.
  - Each successful trade adds one snapshot visible in GET /api/portfolio/history.
- Verify: cd finally/backend && uv run pytest tests/test_trading_flow.py -q

### fin-8ch: finally/test/pages/trade.page.ts
- Scope: Playwright page object for the trading panel.
- Architecture: testing-and-e2e section 2 (Page Objects).
- Interfaces: class TradePage with locators for ticker, quantity, Buy, Sell, and the status message.
- Depends on: finally/frontend/components/TradingPanel.tsx.
- Consumed by: finally/test/specs/trading.spec.ts.
- Acceptance:
  - Locators use getByTestId (or role or label); no raw CSS selectors.
  - Exposes buy and sell methods taking ticker and quantity, plus a status-text reader.
- Verify: cd finally/test && npx tsc --noEmit pages/trade.page.ts

### fin-7xl: finally/test/pages/portfolio.page.ts
- Scope: Playwright page object for portfolio views.
- Architecture: testing-and-e2e section 2.
- Interfaces: class PortfolioPage with locators for portfolio-summary, positions-table, portfolio-heatmap, pnl-chart.
- Depends on: finally/frontend/components/PortfolioSummary.tsx, finally/frontend/components/PositionsTable.tsx, finally/frontend/components/PortfolioHeatmap.tsx, finally/frontend/components/PnlChart.tsx.
- Consumed by: finally/test/specs/portfolio.spec.ts.
- Acceptance:
  - Locators use getByTestId; no raw CSS selectors.
  - Exposes a summary total-value reader and a positions-row counter.
- Verify: cd finally/test && npx tsc --noEmit pages/portfolio.page.ts

### fin-vh4: finally/test/specs/trading.spec.ts
- Scope: Playwright spec for buy and sell in the browser.
- Architecture: testing-and-e2e section 3 Trading.
- Interfaces: file-level describe from @playwright/test using TradePage.
- Depends on: finally/test/pages/trade.page.ts.
- Consumed by: finally/test/e2e.spec.ts (testing-release).
- Acceptance:
  - Buying 10 AAPL decreases cash by 10 times price and shows a position row with quantity 10.
  - Selling 5 AAPL reduces the position to 5.
  - Buying 999999 shows an error and leaves cash unchanged.
  - Selling 999999 shows an error and leaves the position unchanged.
  - Assertions check rendered $ values and quantities, not only visibility.
- Verify: test -f finally/test/specs/trading.spec.ts && grep -q TradePage finally/test/specs/trading.spec.ts && grep -q 999999 finally/test/specs/trading.spec.ts

### fin-5cj: finally/test/specs/portfolio.spec.ts
- Scope: Playwright spec for portfolio views.
- Architecture: testing-and-e2e section 3 Portfolio.
- Interfaces: file-level describe using PortfolioPage and TradePage.
- Depends on: finally/test/pages/portfolio.page.ts, finally/test/pages/trade.page.ts.
- Consumed by: finally/test/e2e.spec.ts (testing-release).
- Acceptance:
  - After buying AAPL, the positions table shows ticker, quantity, and average cost.
  - The heatmap contains at least one rectangle after a buy.
  - The P&L chart renders data points after at least two trades.
  - A fresh start shows $10,000 total value and no position rows.
- Verify: test -f finally/test/specs/portfolio.spec.ts && grep -q PortfolioPage finally/test/specs/portfolio.spec.ts && grep -q portfolio-heatmap finally/test/specs/portfolio.spec.ts

## Future considerations
- Full Playwright execution for both specs belongs to testing-release, once finally/test/playwright.config.ts exists.
- Chat-driven trades and the composed page belong to later phases.
