# FinAlly — Frontend Design & Component Specification

This document specifies the visual theme, layout, mandatory component composition, accessibility/test selectors, and technical requirements for the **FinAlly** Next.js frontend. It is linked from [SPEC.md](../../SPEC.md).

## 1. Visual Design & Color Scheme

- **Dark theme**: backgrounds around `#0d1117` or `#1a1a2e`, muted gray borders, no pure black.
- **Color Palette**:
  - Accent Yellow: `#ecad0a`
  - Blue Primary: `#209dd7`
  - Purple Secondary: `#753991` (submit buttons)
- **Price flash animations**: brief green (uptick) or red (downtick) background highlight on price change, fading over ~500ms via CSS transitions.
- **Connection status indicator**: colored dot in header (green = connected, yellow = reconnecting, red = disconnected).
- **Data-dense Bloomberg-terminal aesthetic**: desktop-first, functional on tablet.
- **Card Panel Presentation**: Every major UI module (Watchlist, Market Overview, Chart, Portfolio, Trading Panel, Chat) must be rendered inside a styled dark card panel with subtle borders (`border border-slate-800`), dark background (`bg-slate-900/90`), and rounded corners (`rounded-xl`). Page scrolling must remain natural (`overflow: auto` / no restrictive `overflow: hidden` on `body`).

## 2. Mandatory UI Component Composition Rule (Hard Requirement)

`finally/frontend/app/page.tsx` MUST be a fully integrated single-page application that mounts and renders **all** core components simultaneously:

1. **Header (`Header.tsx`)**: App heading `"FinAlly"` (`<h1>`), connection status indicator (`data-testid="connection-status"`), live cash balance (`data-testid="cash-balance"`), and live total portfolio value.
2. **Watchlist & Market Overview (`Watchlist.tsx`, `MarketOverview.tsx`, `Sidebar.tsx`)**:
   - Containers with `aria-label="Watchlist"` and `aria-label="Market overview"`.
   - Real ticker rows with symbol, `$`-prefixed live price (flashing green/red on change), daily change %, sparkline SVG/canvas mini-chart accumulated from SSE since page load, and add/remove ticker controls.
   - Clicking any ticker automatically selects it for the main price chart and populates the Trading Panel ticker input; active ticker row is visually highlighted.
3. **Interactive Price Chart (`PriceChart.tsx`)**: Displays price over time for the currently selected ticker (`aria-label` matching `/price chart/i`).
4. **Portfolio Visualizations (`PortfolioSummary.tsx`, `PositionsTable.tsx`, `PortfolioHeatmap.tsx`, `PnlChart.tsx`)**:
   - `PortfolioSummary.tsx` (`data-testid="portfolio-summary"`): total equity, cash, unrealized P&L.
   - `PositionsTable.tsx` (`data-testid="positions-table"`): ticker, quantity, avg cost, current price, unrealized P&L, % change.
   - `PortfolioHeatmap.tsx` (`data-testid="portfolio-heatmap"`): treemap sized by weight, colored by P&L (green = profit, red = loss).
   - `PnlChart.tsx` (`data-testid="pnl-chart"`): line chart of total portfolio value over time from `/api/portfolio/history`.
5. **Trading Panel (`TradingPanel.tsx`)**:
   - `data-testid="trading-panel"` with ticker input, quantity input, quick-select quantity buttons (`1, 5, 10, 50`), Buy and Sell buttons, and inline confirmation/error messages.
   - Market orders with instant fill (no confirmation dialog). Auto-populates ticker when user clicks a ticker in the watchlist/chart.
6. **AI Chat Assistant (`ChatAssistant.tsx`)**:
   - Docked/collapsible chat card with `aria-label="Chat assistant"` (and accessible as AI assistant), active status dot, default initial welcome message (`"Hello! I am FinAlly, your AI trading copilot. Ask me about your portfolio, market trends, or to execute a trade."`).
   - Styled user and assistant bubbles, thinking/loading indicator (`Copilot is thinking...`), message input (`aria-label="Message"` or `aria-label="Chat message"`), Send button + Enter key submission, auto-scroll to newest message.
   - Displays inline trade execution badges (`✓ Trade Fill: SIDE QTY TICKER`), triggers portfolio/watchlist refresh callbacks upon execution, and unwraps/sanitizes any stringified JSON replies so raw `{...}` blocks never appear.

**Strict Anti-Stubbing Rule**: `finally/frontend/app/page.tsx` MUST NOT be a mock, minimal text placeholder, or partial stub omitting any core component.

## 3. Technical Notes

- Native `EventSource` connected to `/api/stream/prices`, registering both `addEventListener("price", ...)` and `onmessage`.
- Canvas/SVG charting library (Lightweight Charts or Recharts) for main chart, P&L chart, and heatmap.
- Same-origin `/api/*` calls — no CORS setup required.
- Tailwind CSS with custom dark theme (`globals.css`, `polish.css`).
