# Implementation plan — application-polish

Active phase: application-polish (Application Polish). Scope is limited to the 10 required_files paths for this phase. Later-phase files are out of scope.

Queue rule: unresolved (open) beads come first; the already-closed page.tsx bead fin-rw1 comes last. Dependencies are recorded only where a real import or fixture dependency exists.

## Bead map

### fin-b3f: finally/.gitignore
- Scope: ignore rules for the layout root so build output, dependency folders, the SQLite database file, and local env files are not committed.
- Architecture: layout root is `finally`; SQLite persists to `finally/db/finally.db`; Next.js static export is produced in `finally/frontend/out`.
- Interfaces: none (configuration file).
- Depends on: <none>
- Consumed by: <none>
- Acceptance: ignores `node_modules/`, `.next/`, `frontend/out/`, `__pycache__/`, `.venv/`, `*.db`, `.env`, and `test-results/`; does not ignore `finally/frontend/out/index.html` used as a reference artifact.
- Verify: `test -f finally/.gitignore && grep -q "node_modules" finally/.gitignore && grep -q "\.env" finally/.gitignore`

### fin-qnh: finally/frontend/app/polish.css
- Scope: custom dark-theme styles layered on Tailwind (per frontend-ui spec §1 and §3).
- Architecture: frontend uses Tailwind with a custom dark theme in `globals.css` and `polish.css`.
- Interfaces: CSS classes for price flash (green uptick, red downtick, ~500ms fade via CSS transitions); connection-status dot colors (green connected, yellow reconnecting, red disconnected).
- Depends on: <none>
- Consumed by: finally/frontend/app/page.tsx (fin-rw1), which imports the stylesheet through the app layout.
- Acceptance: background near `#0d1117` or `#1a1a2e`; accent colors `#ecad0a`, `#209dd7`, `#753991` applied; card panels use `border-slate-800`, `bg-slate-900/90`, `rounded-xl`; body does not use `overflow: hidden`; no pure black backgrounds.
- Verify: `test -f finally/frontend/app/polish.css && grep -q "price-flash\|#ecad0a" finally/frontend/app/polish.css`

### fin-dpk: finally/frontend/postcss.config.mjs
- Scope: PostCSS configuration enabling Tailwind CSS processing for the Next.js build.
- Architecture: Next.js TypeScript project built as a static export (`output: 'export'`); Tailwind is the styling layer.
- Interfaces: default export object with `plugins` containing `tailwindcss` and `autoprefixer`.
- Depends on: <none>
- Consumed by: the Next.js build (`npm run build` in `finally/frontend`).
- Acceptance: file exports a valid PostCSS config; the build resolves the Tailwind plugin; no runtime code.
- Verify: `test -f finally/frontend/postcss.config.mjs && (cd finally/frontend && npm run build)`

### fin-klp: finally/scripts/start_windows.ps1
- Scope: PowerShell launcher that starts the Docker Compose app on Windows and waits for `/api/health`.
- Architecture: the app is one container; the server listens on port 8010 (E2E harness) and the production port defined in SPEC.
- Interfaces: script takes no required parameters; it runs `docker compose up -d --build` from the repository root and polls `http://localhost:8010/api/health`.
- Depends on: <none>
- Consumed by: operators on Windows; referenced by the rig's start documentation.
- Acceptance: exits non-zero when Docker is missing or the health check times out; prints the dashboard URL on success; does not call `bd`, `gt`, or write outside the repository.
- Verify: `test -f finally/scripts/start_windows.ps1 && grep -q "docker" finally/scripts/start_windows.ps1`

### fin-7ni: finally/scripts/stop_windows.ps1
- Scope: PowerShell script that stops the Docker Compose app started by start_windows.ps1.
- Architecture: same compose project as the launcher.
- Interfaces: runs `docker compose down` from the repository root; takes no required parameters.
- Depends on: <none>
- Consumed by: operators on Windows.
- Acceptance: stops containers without deleting the `finally/db` volume unless an explicit reset flag is passed; exits 0 when nothing is running.
- Verify: `test -f finally/scripts/stop_windows.ps1 && grep -q "docker" finally/scripts/stop_windows.ps1`

### fin-e74: finally/test/specs/chat.spec.ts
- Scope: Playwright E2E specification for the AI chat assistant (testing-and-e2e §3 "AI Chat").
- Architecture: tests run in the `playwright` container against `http://app:8010` with `LLM_MOCK=true`.
- Interfaces: uses Page Objects from `finally/test/pages/chat.page.ts` (ChatPage) and semantic locators only (`getByRole`, `getByLabel`, `getByText`).
- Depends on: <none>
- Consumed by: `finally/test/specs/mvp.spec.ts` (fin-1um) only through shared scenarios, not by import.
- Acceptance: send "What's my portfolio value?" shows the user message, clears input, and renders a non-empty assistant reply that never contains raw `{...}` JSON; "Buy 5 AAPL" shows `✓ Trade Fill: BUY 5 AAPL` and updates portfolio; "Add TSLA to watchlist" adds TSLA; `Copilot is thinking...` is visible while pending; Enter key and Send button both submit.
- Verify: `test -f finally/test/specs/chat.spec.ts && grep -q "Trade Fill" finally/test/specs/chat.spec.ts`

### fin-eej: finally/test/specs/sse.spec.ts
- Scope: Playwright E2E specification for SSE streaming (testing-and-e2e §3 "SSE Streaming").
- Architecture: browser connects `EventSource` to `/api/stream/prices`; status indicator reflects connection state.
- Interfaces: `data-testid="connection-status"`; price events via `addEventListener("price", ...)`.
- Depends on: <none>
- Consumed by: finally/test/specs/mvp.spec.ts (fin-1um) by shared scenarios only.
- Acceptance: connection turns green; at least one ticker price changes within 5s; at least 3 tickers change within 10s; status returns to green after a server restart; assertions check real rendered price text with a `$` prefix.
- Verify: `test -f finally/test/specs/sse.spec.ts && grep -q "connection-status" finally/test/specs/sse.spec.ts`

### fin-tel: finally/test/specs/navigation.spec.ts
- Scope: Playwright E2E specification for ticker selection and chart switching (testing-and-e2e §3 "Navigation").
- Architecture: clicking a watchlist ticker selects it for PriceChart and populates the TradingPanel ticker input.
- Interfaces: PriceChart `aria-label` matching `/price chart/i`; watchlist region `aria-label="Watchlist"`.
- Depends on: <none>
- Consumed by: none.
- Acceptance: clicking AAPL shows "AAPL" in the chart region; clicking AAPL then MSFT switches the chart to MSFT; the selected row has an active visual indicator and the TradingPanel ticker input reflects the selection.
- Verify: `test -f finally/test/specs/navigation.spec.ts && grep -q "MSFT" finally/test/specs/navigation.spec.ts`

### fin-1um: finally/test/specs/mvp.spec.ts
- Scope: full happy-path smoke journey (testing-and-e2e §3 "Full Happy Path").
- Architecture: single Chromium project; LLM_MOCK=true; database reset by recreating the test container volume before the file.
- Interfaces: DashboardPage, WatchlistPage, TradePage, PortfolioPage, ChatPage from `finally/test/pages/`.
- Depends on: <none>
- Consumed by: none.
- Acceptance: load shows 10 default tickers (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX) and `$10,000`; buy 5 AAPL shows the position; sell 3 AAPL updates cash; add PYPL and remove NFLX; chat "What's my portfolio?" returns a reply; heatmap renders rectangles in `portfolio-heatmap`.
- Verify: `test -f finally/test/specs/mvp.spec.ts && grep -q "PYPL" finally/test/specs/mvp.spec.ts`

### fin-rw1: finally/frontend/app/page.tsx
- Status: bead is closed and already green; listed last in the queue.
- Scope: single integrated page that mounts all core components simultaneously (frontend-ui §2 Mandatory Composition).
- Architecture: Header, Watchlist, MarketOverview, Sidebar, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, ChatAssistant.
- Interfaces: default export page component; `<h1>FinAlly</h1>`; `data-testid` values `connection-status`, `cash-balance`, `portfolio-summary`, `positions-table`, `portfolio-heatmap`, `pnl-chart`, `trading-panel`.
- Depends on: finally/frontend/app/polish.css (fin-qnh) for styling; finally/frontend/postcss.config.mjs (fin-dpk) for the build.
- Consumed by: all Playwright specs in finally/test/specs/.
- Acceptance: no core component is omitted; file is not a stub; `npm run build` succeeds in `finally/frontend`.
- Verify: `test -f finally/frontend/app/page.tsx && (cd finally/frontend && npm run build)`

## Shared gate

The phase gate checks every required file and runs `npm run build` in `finally/frontend`. Unresolved beads above must pass before fin-rw1 is re-verified.

## Future considerations

- Massive live-data E2E coverage is outside this phase.
