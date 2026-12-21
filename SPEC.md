# FinAlly — AI Trading Workstation

## Project Specification (Hierarchical Index)

**FinAlly (Finance Ally)** is a single-container, AI-powered trading workstation that streams live market data via SSE, lets users trade a simulated `$10,000` portfolio with instant market orders, visualizes holdings via a treemap heatmap and P&L history chart, and integrates an LLM trading copilot that analyzes positions and auto-executes trades and watchlist changes.

This document defines the **overall outcome, acceptance criteria, canonical API routes, delivery contract, and component index**. Detailed technical specifications live in the linked documents below; all agents (`analyst`, `architect`, `planner`, `polecat`, `tester`, `qa`) must treat `SPEC.md` and its linked documents as a single authoritative specification bundle.

---

## Component & Documentation Index

| Area / Component | Specification Document | Scope |
|---|---|---|
| Tech Stack, Layout & Deployment | [docs/TECH_STACK.md](docs/TECH_STACK.md) | Single-container architecture, `finally/` directory layout, static serving contract, env vars, two-stage `Dockerfile`, volume persistence, start/stop scripts |
| Market Data & SSE Streaming | [docs/specs/market-data.md](docs/specs/market-data.md) | `MarketDataProvider` interface, GBM simulator, Massive REST poller, shared `PriceCache`, `GET /api/stream/prices` SSE & EventSource compatibility rule |
| Database & Portfolio Engine | [docs/specs/database-and-portfolio.md](docs/specs/database-and-portfolio.md) | SQLite lazy init, 6-table schema, `$10,000` + 10-ticker seed data, buy/sell validation (no short selling), weighted avg cost, 30s + post-trade snapshots |
| API Contracts | [docs/specs/api-contracts.md](docs/specs/api-contracts.md) | Canonical REST & SSE route table (verbatim), Pydantic request/response contracts in `finally/backend/app/api/schemas.py` |
| AI Trading Assistant (LLM) | [docs/specs/llm-assistant.md](docs/specs/llm-assistant.md) | LiteLLM → OpenRouter (`openrouter/openai/gpt-oss-120b`, Cerebras), direct HTTP fallback, live price context, structured output schema, resilient parser & UI sanitization, `LLM_MOCK=true` |
| Frontend Design & UI | [docs/specs/frontend-ui.md](docs/specs/frontend-ui.md) | Dark terminal theme, color palette, mandatory composition of all 6 UI modules in `finally/frontend/app/page.tsx`, exact `data-testid`/`aria-label` selectors, anti-stubbing rule |
| Testing & Playwright E2E | [docs/specs/testing-and-e2e.md](docs/specs/testing-and-e2e.md) | Backend/frontend unit tests, `test/docker-compose.test.yml`, `playwright.config.ts`, Page Objects, mandatory E2E scenarios, volume-recreation DB reset, content & interaction rules |
| Delivery Phases | [docs/specs/delivery-phases.md](docs/specs/delivery-phases.md) | Phases 1–8 goals, deliverables, exit criteria, and dependency flow |

---

## Target Outcome & Acceptance Criteria

When a user runs a single Docker command (`docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally`) or a provided start script and opens `http://localhost:8010` (no login/signup):

1. **Real Dashboard on First Load**: `GET /` serves the Next.js static export (`finally/frontend/out/index.html`) — never a hardcoded placeholder — showing the `"FinAlly"` heading, `$10,000` virtual cash, connection status indicator, 10 default tickers (`AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`) with live-streaming prices, interactive price chart, portfolio summary/positions/heatmap/P&L chart, trading panel, and docked AI chat copilot simultaneously.
2. **Live Streaming Market Data**: Prices update continuously over `GET /api/stream/prices` (GBM simulator by default, Massive REST API when `MASSIVE_API_KEY` is set) with green/red flash animations and progressive sparklines; `EventSource` reconnects automatically on disconnect.
3. **Instant Simulated Trading & Watchlist CRUD**: Market buy/sell orders fill immediately with zero fees, update cash/positions/P&L/snapshots, and persist in SQLite (`finally/db/finally.db`). Insufficient cash and selling more than owned (no short selling) are rejected with 4xx errors. Users can add/remove watchlist tickers manually or via AI chat.
4. **Agentic AI Copilot**: `POST /api/chat` injects live ticker prices and portfolio state, returns clean natural-language text (never raw `{...}` JSON), auto-executes valid trades/watchlist changes with inline fill badges, supports deterministic `LLM_MOCK=true`, and falls back to direct OpenRouter HTTP POST if LiteLLM fails.
5. **Verified End-to-End**: All backend pytest suites, frontend component tests, and the full Playwright Chromium suite (`npx playwright test --project=chromium`, never `--list`) pass with real content assertions, real browser interactions, and zero console/asset 404 errors.

---

## Canonical API Endpoints (Authoritative — Verbatim)

All HTTP routes in `architecture.md`, backend routers, and tests MUST match this table verbatim (no aliases or extra convenience routes). See [docs/specs/api-contracts.md](docs/specs/api-contracts.md) for payload contracts.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stream/prices` | SSE stream of live price updates |
| GET | `/api/portfolio` | Current positions, cash balance, total value, unrealized P&L |
| POST | `/api/portfolio/trade` | Execute a trade: `{ticker, quantity, side}` |
| GET | `/api/portfolio/history` | Portfolio value snapshots over time (for P&L chart) |
| GET | `/api/watchlist` | Current watchlist tickers with latest prices |
| POST | `/api/watchlist` | Add a ticker: `{ticker}` |
| DELETE | `/api/watchlist/{ticker}` | Remove a ticker |
| POST | `/api/chat` | Send a message, receive complete JSON response (message + executed actions) |
| GET | `/api/health` | Read-only health check (for Docker/deployment) |

---

## Workflow & Delivery Contract

```yaml
delivery_phases:
  - id: project-foundation
    title: Project Foundation
    spec_focus: Project Foundation
    required_files:
      - finally/backend/pyproject.toml
      - finally/backend/app/main.py
      - finally/backend/app/api/__init__.py
      - finally/backend/tests/test_health.py
      - finally/frontend/package.json
      - finally/frontend/tsconfig.json
      - finally/frontend/next.config.js
      - finally/frontend/app/layout.tsx
      - finally/frontend/app/page.tsx
      - finally/frontend/app/globals.css
    qa_verify_command: 'test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)'
    depends_on: []
  - id: project-foundation-support
    title: Project Foundation Support
    spec_focus: Project Foundation
    required_files:
      - finally/backend/app/db/schema.sql
      - finally/backend/app/db/seed.py
      - finally/backend/tests/test_schema.py
      - finally/frontend/next-env.d.ts
      - finally/Dockerfile
      - finally/docker-compose.yml
      - finally/.env.example
      - finally/scripts/start_mac.sh
      - finally/scripts/stop_mac.sh
      - finally/db/.gitkeep
    qa_verify_command: 'test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && (cd finally/backend && uv run pytest tests/test_schema.py -q)'
    depends_on: [project-foundation]
  - id: core-market-infrastructure
    title: Core Market Infrastructure
    spec_focus: Core Market Infrastructure
    required_files:
      - finally/backend/app/market/__init__.py
      - finally/backend/app/market/base.py
      - finally/backend/app/market/simulator.py
      - finally/backend/app/market/massive_client.py
      - finally/backend/app/market/cache.py
      - finally/backend/app/market/stream.py
      - finally/backend/app/market/poller.py
      - finally/backend/app/api/routes_stream.py
      - finally/backend/tests/test_market.py
      - finally/backend/uv.lock
    qa_verify_command: 'test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run pytest tests/test_market.py -q)'
    depends_on: [project-foundation-support]
  - id: database-portfolio-engine
    title: Database & Portfolio Engine
    spec_focus: Database & Portfolio Engine
    required_files:
      - finally/backend/app/db/__init__.py
      - finally/backend/app/db/connection.py
      - finally/backend/app/portfolio/__init__.py
      - finally/backend/app/portfolio/repository.py
      - finally/backend/app/portfolio/engine.py
      - finally/backend/app/portfolio/snapshots.py
      - finally/backend/app/api/schemas.py
      - finally/backend/app/api/routes_portfolio.py
      - finally/backend/tests/test_portfolio.py
      - finally/backend/tests/test_portfolio_api.py
    qa_verify_command: 'test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)'
    depends_on: [core-market-infrastructure]
  - id: watchlist-market-ui
    title: Watchlist & Market UI
    spec_focus: Watchlist & Market UI
    required_files:
      - finally/backend/app/api/routes_watchlist.py
      - finally/backend/tests/test_watchlist_api.py
      - finally/frontend/components/Header.tsx
      - finally/frontend/components/Sidebar.tsx
      - finally/frontend/components/MarketOverview.tsx
      - finally/frontend/components/Watchlist.tsx
      - finally/frontend/components/PriceChart.tsx
      - finally/test/pages/watchlist.page.ts
      - finally/test/specs/watchlist.spec.ts
      - finally/test/package.json
    qa_verify_command: 'test -f finally/backend/app/api/routes_watchlist.py && test -f finally/backend/tests/test_watchlist_api.py && test -f finally/frontend/components/Header.tsx && test -f finally/frontend/components/Sidebar.tsx && test -f finally/frontend/components/MarketOverview.tsx && test -f finally/frontend/components/Watchlist.tsx && test -f finally/frontend/components/PriceChart.tsx && test -f finally/test/pages/watchlist.page.ts && test -f finally/test/specs/watchlist.spec.ts && test -f finally/test/package.json && (cd finally/backend && uv run pytest tests/test_watchlist_api.py -q) && (cd finally/frontend && npm run build)'
    depends_on: [database-portfolio-engine]
  - id: portfolio-visualisation-trading
    title: Portfolio Visualisation & Trading
    spec_focus: Portfolio Visualisation & Trading
    required_files:
      - finally/frontend/components/PortfolioSummary.tsx
      - finally/frontend/components/TradingPanel.tsx
      - finally/frontend/components/PositionsTable.tsx
      - finally/frontend/components/PnlChart.tsx
      - finally/frontend/components/PortfolioHeatmap.tsx
      - finally/backend/tests/test_trading_flow.py
      - finally/test/pages/trade.page.ts
      - finally/test/pages/portfolio.page.ts
      - finally/test/specs/trading.spec.ts
      - finally/test/specs/portfolio.spec.ts
    qa_verify_command: 'test -f finally/frontend/components/PortfolioSummary.tsx && test -f finally/frontend/components/TradingPanel.tsx && test -f finally/frontend/components/PositionsTable.tsx && test -f finally/frontend/components/PnlChart.tsx && test -f finally/frontend/components/PortfolioHeatmap.tsx && test -f finally/backend/tests/test_trading_flow.py && test -f finally/test/pages/trade.page.ts && test -f finally/test/pages/portfolio.page.ts && test -f finally/test/specs/trading.spec.ts && test -f finally/test/specs/portfolio.spec.ts && (cd finally/backend && uv run pytest tests/test_portfolio_api.py tests/test_trading_flow.py -q) && (cd finally/frontend && npm run build)'
    depends_on: [database-portfolio-engine, watchlist-market-ui]
  - id: ai-trading-assistant
    title: AI Trading Assistant
    spec_focus: AI Trading Assistant
    required_files:
      - finally/backend/app/llm/__init__.py
      - finally/backend/app/llm/client.py
      - finally/backend/app/llm/prompts.py
      - finally/backend/app/llm/parser.py
      - finally/backend/app/llm/chat_service.py
      - finally/backend/app/api/routes_chat.py
      - finally/backend/tests/test_llm.py
      - finally/frontend/components/ChatAssistant.tsx
      - finally/frontend/components/ChatAssistant.test.tsx
      - finally/test/pages/chat.page.ts
    qa_verify_command: 'test -f finally/backend/app/llm/__init__.py && test -f finally/backend/app/llm/client.py && test -f finally/backend/app/llm/prompts.py && test -f finally/backend/app/llm/parser.py && test -f finally/backend/app/llm/chat_service.py && test -f finally/backend/app/api/routes_chat.py && test -f finally/backend/tests/test_llm.py && test -f finally/frontend/components/ChatAssistant.tsx && test -f finally/frontend/components/ChatAssistant.test.tsx && test -f finally/test/pages/chat.page.ts && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)'
    depends_on: [portfolio-visualisation-trading]
  - id: application-polish
    title: Application Polish
    spec_focus: Application Polish
    required_files:
      - finally/frontend/app/polish.css
      - finally/.gitignore
      - finally/frontend/app/page.tsx
      - finally/scripts/start_windows.ps1
      - finally/scripts/stop_windows.ps1
      - finally/test/specs/chat.spec.ts
      - finally/test/specs/sse.spec.ts
      - finally/test/specs/navigation.spec.ts
      - finally/test/specs/mvp.spec.ts
    qa_verify_command: 'test -f finally/frontend/app/polish.css && test -f finally/.gitignore && test -f finally/frontend/app/page.tsx && test -f finally/scripts/start_windows.ps1 && test -f finally/scripts/stop_windows.ps1 && test -f finally/test/specs/chat.spec.ts && test -f finally/test/specs/sse.spec.ts && test -f finally/test/specs/navigation.spec.ts && test -f finally/test/specs/mvp.spec.ts && (for c in Header Watchlist MarketOverview PriceChart PortfolioSummary PositionsTable TradingPanel ChatAssistant; do grep -q "<$c" finally/frontend/app/page.tsx || exit 1; done) && (cd finally/frontend && npm run build)'
    depends_on: [ai-trading-assistant]
  - id: testing-release
    title: Testing & Release
    spec_focus: Testing & Release
    required_files:
      - finally/planning/PLAN.md
      - finally/test/playwright.config.ts
      - finally/test/docker-compose.test.yml
      - finally/test/pages/dashboard.page.ts
      - finally/test/fixtures/base.ts
      - finally/test/api/helpers.ts
      - finally/backend/tests/test_api.py
      - finally/test/e2e.spec.ts
      - finally/test/specs/dashboard.spec.ts
    qa_verify_command: 'test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)'
    depends_on: [application-polish]
```

---

## Design Output Contract (`architecture.md`)

Automated workflow validation enforces these normative rules on `architecture.md`:

1. **Required Headings**: `## Overview`, `## Planned file layout`, `## Module / bead ownership`, `## HTTP + entrypoint integration`, `## Delivery phases`, `## Requirements`, `## Unit tests`, `## Integration and testing`, `## Docker & Deployment`, `## E2E / integration testing`, `## Acceptance mapping`.
2. **Canonical Requirement IDs**: One `### <phase-id>` under `## Requirements` for each of the 9 canonical IDs (`project-foundation`, `project-foundation-support`, `core-market-infrastructure`, `database-portfolio-engine`, `watchlist-market-ui`, `portfolio-visualisation-trading`, `ai-trading-assistant`, `application-polish`, `testing-release`). Do not invent additional IDs.
3. **Delivery Phase YAML & Frontend Build Gate**: `## Delivery phases` MUST include the `delivery_phases` YAML block with exact literal `finally/` paths (no wildcards), single-line quoted `qa_verify_command` verifying every owned `required_files` path (and no unowned build outputs), and `(cd finally/frontend && npm run build)` exactly once in every phase delivering `finally/frontend/` files.
4. **Route Verbatim Rule**: Any HTTP route table MUST match the Canonical API Endpoints table above verbatim.
5. **Path Prefix Rule**: Layout root is `finally`. Every backticked file path MUST use the `finally/` prefix (never `./` or bare `backend/`/`frontend/`).
6. **Two-Stage Docker Rule**: `## Docker & Deployment` MUST explicitly describe Stage 1 (`node:20-slim`), Stage 2 (`python:3.12-slim`), the `finally/frontend/out/` handoff, port `8010`, and `uvicorn app.main:app --host 0.0.0.0 --port 8010` (see [docs/TECH_STACK.md](docs/TECH_STACK.md)).
