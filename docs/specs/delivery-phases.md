# FinAlly — Delivery Phases & Exit Criteria

This document details the eight user-facing delivery phases (mapped to the nine canonical phase IDs in [SPEC.md](../../SPEC.md)) and their goals, deliverables, and exit criteria.

## Phase Mapping

| User-facing phase | Canonical design phase ID(s) |
|---|---|
| Phase 1 — Project Foundation | `project-foundation`, `project-foundation-support` |
| Phase 2 — Core Market Infrastructure | `core-market-infrastructure` |
| Phase 3 — Database & Portfolio Engine | `database-portfolio-engine` |
| Phase 4 — Watchlist & Market UI | `watchlist-market-ui` |
| Phase 5 — Portfolio Visualisation & Trading | `portfolio-visualisation-trading` |
| Phase 6 — AI Trading Assistant | `ai-trading-assistant` |
| Phase 7 — Application Polish | `application-polish` |
| Phase 8 — Testing & Release | `testing-release` |

`project-foundation-support` is a machine-facing split of Phase 1 so that Docker/scripts and SQLite initialization can be verified independently. Always use the canonical phase IDs verbatim in `architecture.md`.

---

## Phase 1 — Project Foundation (`project-foundation`, `project-foundation-support`)
- **Goal**: Runnable application skeleton that builds and starts cleanly.
- **Deliverables**: Repository structure, Next.js static export setup, FastAPI + `uv` project, `Dockerfile`, `docker-compose.yml`, cross-platform start/stop scripts, `.env.example`, static frontend serving, `/api/health`, SQLite schema & seed initialization.
- **Exit Criteria**: App starts in Docker, `/api/health` returns 200, `GET /` serves real exported dashboard HTML (never a placeholder).

## Phase 2 — Core Market Infrastructure (`core-market-infrastructure`)
- **Goal**: Live market data platform powering all downstream views.
- **Deliverables**: `MarketDataProvider` interface, GBM simulator, Massive REST client, env-driven selection, in-memory `PriceCache`, background poller/sim task, `GET /api/stream/prices` SSE endpoint.
- **Exit Criteria**: Live prices stream continuously, SSE reconnects automatically, simulator and Massive client are interchangeable.

## Phase 3 — Database & Portfolio Engine (`database-portfolio-engine`)
- **Goal**: Persistent portfolio management and trade execution.
- **Deliverables**: SQLite connection & lazy init, repository layer, trade execution engine (buy/sell validation, avg cost, cash updates), 30s + post-trade snapshot recording, portfolio API schemas and routes.
- **Exit Criteria**: Trades execute and validate properly, cash/positions/P&L calculations are verified, data persists across restarts.

## Phase 4 — Watchlist & Market UI (`watchlist-market-ui`)
- **Goal**: Real-time market monitoring interface.
- **Deliverables**: Watchlist API routes + tests, `Header`, `Sidebar`, `MarketOverview`, `Watchlist` (flash animations, sparklines, add/remove), `PriceChart`, ticker selection state, watchlist Playwright page object & spec.
- **Exit Criteria**: Watchlist updates live via SSE, charts update continuously, flash animations work, add/remove tickers works.

## Phase 5 — Portfolio Visualisation & Trading (`portfolio-visualisation-trading`)
- **Goal**: Complete manual trading workstation.
- **Deliverables**: `PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap`, backend trading flow tests, trade & portfolio Playwright page objects and specs.
- **Exit Criteria**: Users execute buy/sell orders with instant fill, portfolio and visualizations update immediately, snapshots record correctly.

## Phase 6 — AI Trading Assistant (`ai-trading-assistant`)
- **Goal**: Agentic AI copilot with live price context and trade auto-execution.
- **Deliverables**: LiteLLM + OpenRouter direct HTTP fallback, live-price prompt builder, resilient multi-key parser, chat service & `POST /api/chat`, `LLM_MOCK=true` mode, `ChatAssistant` UI + RTL tests + Playwright page object.
- **Exit Criteria**: AI responds with clean natural language (never raw JSON), uses real-time prices, auto-executes trades with inline badges, mock mode is deterministic.

## Phase 7 — Application Polish (`application-polish`)
- **Goal**: Cohesive, production-grade dark terminal UX.
- **Deliverables**: `polish.css`, `.gitignore`, Windows PowerShell start/stop scripts, fully composed `frontend/app/page.tsx` mounting all 8 core modules simultaneously, Playwright specs for `chat`, `sse`, `navigation`, and `mvp`.
- **Exit Criteria**: All core components (`Header`, `Watchlist`, `MarketOverview`, `PriceChart`, `PortfolioSummary`, `PositionsTable`, `TradingPanel`, `ChatAssistant`) mounted and interactive simultaneously; stable under continuous SSE streaming.

## Phase 8 — Testing & Release (`testing-release`)
- **Goal**: End-to-end validation and release readiness.
- **Deliverables**: `planning/PLAN.md`, `playwright.config.ts`, `docker-compose.test.yml`, remaining Page Objects/fixtures/helpers, `backend/tests/test_api.py`, `test/e2e.spec.ts`, `test/specs/dashboard.spec.ts`, trading workflow tests (buy, sell, insufficient cash, sell more than owned (rejected)).
- **Mandatory Verification Command**:
  `(cd finally/backend && uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`
  (Enumeration-only `--list` is strictly forbidden.)
- **Exit Criteria**: 100% Playwright tests pass in Chromium (0 failed, 0 skipped), all backend/frontend unit tests pass, zero `/_next/static/*` 404s or console errors, fresh clone + Docker run works cleanly.

---

## Delivery Dependency Flow

```text
Phase 1 — Project Foundation (project-foundation → project-foundation-support)
            │
            ▼
Phase 2 — Core Market Infrastructure (core-market-infrastructure)
            │
            ▼
Phase 3 — Database & Portfolio Engine (database-portfolio-engine)
            │
     ┌──────┴──────┐
     ▼             ▼
Phase 4       Phase 5
(watchlist)   (portfolio-visualisation-trading)
     │             │
     └──────┬──────┘
            ▼
Phase 6 — AI Trading Assistant (ai-trading-assistant)
            │
            ▼
Phase 7 — Application Polish (application-polish)
            │
            ▼
Phase 8 — Testing & Release (testing-release)
```
