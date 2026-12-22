# Implementation plan — application-polish

Active phase: application-polish. Required paths: 10 (see Bead map). Bead IDs come from `bd list --limit=0 --status=open,in_progress` in this session.

## Phase gate (shared verification)

Every bead's Verify must pass this command from the rig root (`fin/mayor/rig`):

test -f finally/frontend/app/polish.css && test -f finally/frontend/postcss.config.mjs && test -f finally/.gitignore && test -f finally/frontend/app/page.tsx && test -f finally/scripts/start_windows.ps1 && test -f finally/scripts/stop_windows.ps1 && test -f finally/test/specs/chat.spec.ts && test -f finally/test/specs/sse.spec.ts && test -f finally/test/specs/navigation.spec.ts && test -f finally/test/specs/mvp.spec.ts && (for c in Header Sidebar Watchlist MarketOverview PriceChart PortfolioSummary PositionsTable PortfolioHeatmap PnlChart TradingPanel ChatAssistant; do grep -q "<$c" finally/frontend/app/page.tsx || exit 1; done) && (cd finally/frontend && npm run build)

Queue order: unresolved debt first. The page bead owns the component-tag grep and the production build, so it leads; its dependencies follow it.

## Bead map

### fin-rw1: finally/frontend/app/page.tsx
- Scope: single dashboard page composing Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, and ChatAssistant.
- Architecture: frontend component list in architecture.md Overview; frontend-ui spec in docs/specs/frontend-ui.md.
- Interfaces: default export page component; imports each component from finally/frontend/components/.
- Depends on: finally/frontend/app/polish.css (fin-qnh), finally/frontend/postcss.config.mjs (fin-dpk).
- Consumed by: finally/test/specs/navigation.spec.ts, finally/test/specs/mvp.spec.ts.
- Acceptance: each of the 11 component tags appears in page.tsx; the dashboard renders all panels in the SPEC layout; no placeholder content.
- Verify: the phase gate above, run in full. The grep loop must check all 11 tags, and `(cd finally/frontend && npm run build)` must succeed.

### fin-qnh: finally/frontend/app/polish.css
- Scope: price flash keyframes and scrollbar styling.
- Architecture: Frontend styling section; polish.css holds keyframes and scrollbars, separate from the Tailwind @theme tokens in globals.css.
- Interfaces: CSS classes for price-up and price-down flash keyframes and scrollbar rules.
- Depends on: finally/frontend/app/globals.css (existing foundation file).
- Consumed by: finally/frontend/app/page.tsx (fin-rw1).
- Acceptance: file exists; flash keyframes and scrollbar rules are defined; no hardcoded colors outside the dark-theme palette.
- Verify: the phase gate above.
- Status: in progress (fin-qnh). The closed-bead artifact check is not yet independently confirmed. Confirm the file exists and is non-empty before closing.

### fin-dpk: finally/frontend/postcss.config.mjs
- Scope: register the Tailwind PostCSS plugin so the production build compiles utilities such as border-slate-800, bg-slate-900/90, and rounded-xl.
- Architecture: Frontend styling section; Tailwind v4 is declared as a dev dependency in finally/frontend/package.json.
- Interfaces: default export of a PostCSS config object with the Tailwind plugin.
- Depends on: finally/frontend/package.json (dev dependency Tailwind).
- Consumed by: finally/frontend/app/globals.css, the production build.
- Acceptance: file exists; the Tailwind plugin is registered; the build compiles utilities.
- Verify: the phase gate above.

### fin-b3f: finally/.gitignore
- Scope: ignore build outputs, dependencies, the SQLite database, and env files.
- Architecture: repository-level files; finally/db/.gitkeep is kept, finally/db/finally.db is ignored.
- Interfaces: none (ignore patterns only).
- Depends on: none.
- Consumed by: repository root; no code imports it.
- Acceptance: file exists; node_modules, .next, out, *.db, and .env are ignored; .env.example is not ignored.
- Verify: the phase gate above.

### fin-klp: finally/scripts/start_windows.ps1
- Scope: Windows start script for the Docker-based run.
- Architecture: repository-level scripts; mirrors start_mac.sh.
- Interfaces: PowerShell entry script; no exported functions.
- Depends on: finally/docker-compose.yml, finally/.env.example.
- Consumed by: operator (direct run).
- Acceptance: file exists; it builds and starts the compose service; it reports the port; it does not print secrets.
- Verify: the phase gate above.

### fin-7ni: finally/scripts/stop_windows.ps1
- Scope: Windows stop script that stops the compose service.
- Architecture: repository-level scripts; mirrors stop_mac.sh.
- Interfaces: PowerShell entry script; no exported functions.
- Depends on: finally/docker-compose.yml.
- Consumed by: operator (direct run).
- Acceptance: file exists; it stops the compose service without deleting the database volume.
- Verify: the phase gate above.

### fin-e74: finally/test/specs/chat.spec.ts
- Scope: E2E spec for the ChatAssistant flow.
- Architecture: E2E harness files; docs/specs/testing-and-e2e.md.
- Interfaces: Playwright test file; no exports.
- Depends on: finally/frontend/app/page.tsx (fin-rw1).
- Consumed by: test runner.
- Acceptance: spec file exists; it covers sending a message and rendering the reply; it runs under LLM_MOCK=true.
- Verify: the phase gate above.

### fin-eej: finally/test/specs/sse.spec.ts
- Scope: E2E spec for the price SSE stream.
- Architecture: E2E harness files; GET /api/stream/prices.
- Interfaces: Playwright test file; no exports.
- Depends on: finally/frontend/app/page.tsx (fin-rw1).
- Consumed by: test runner.
- Acceptance: spec file exists; it confirms price updates arrive over the stream.
- Verify: the phase gate above.

### fin-tel: finally/test/specs/navigation.spec.ts
- Scope: E2E spec for dashboard navigation and layout.
- Architecture: E2E harness files; frontend component list.
- Interfaces: Playwright test file; no exports.
- Depends on: finally/frontend/app/page.tsx (fin-rw1).
- Consumed by: test runner.
- Acceptance: spec file exists; it confirms the panels render at the expected layout.
- Verify: the phase gate above.

### fin-1um: finally/test/specs/mvp.spec.ts
- Scope: end-to-end MVP smoke test (watchlist, trade, portfolio).
- Architecture: E2E harness files; docs/specs/testing-and-e2e.md.
- Interfaces: Playwright test file; no exports.
- Depends on: finally/frontend/app/page.tsx (fin-rw1), finally/test/specs/chat.spec.ts (fin-e74).
- Consumed by: test runner.
- Acceptance: spec file exists; it covers the MVP user path end to end.
- Verify: the phase gate above.

## Future considerations

- Later phases own backend, database, and market-data files. They are out of scope here.
