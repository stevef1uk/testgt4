# Architecture for fin

## Overview

FinAlly is a single-container AI trading workstation with simulated virtual cash ($10,000 seed). The backend is FastAPI managed by `uv`; the frontend is a Next.js TypeScript project built as a static export (`output: 'export'`) and served by FastAPI on the same origin. SQLite persists portfolio state in `finally/db/finally.db`. Live prices stream over SSE from `GET /api/stream/prices`, sourced from a GBM simulator by default or the Massive REST poller when `MASSIVE_API_KEY` is set. The AI copilot (`POST /api/chat`) uses LiteLLM via OpenRouter, with a direct HTTP fallback and a deterministic `LLM_MOCK=true` mode.

Major components:
- Market data: `MarketDataProvider` base, GBM simulator, Massive client, shared in-memory `PriceCache`, background poller, SSE stream.
- Database: lazy SQLite init from `finally/backend/app/db/schema.sql` and `finally/backend/app/db/seed.py`, six tables, default seed of 10 tickers and `$10,000` cash.
- Portfolio engine: market-order buy/sell validation (no short selling, zero fees), weighted average cost, snapshots every 30s and after each trade.
- Watchlist CRUD and portfolio/trade REST routes.
- LLM assistant: prompt builder with live prices, resilient parser, auto-execution of trades and watchlist changes, persisted chat history.
- Frontend: a single page composing Header, Watchlist, MarketOverview, Sidebar, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, and ChatAssistant.

Constraints: market orders only; no auth; no CORS (same-origin); `GET /` must serve the real exported dashboard and never a placeholder page (503 diagnostic if the export is missing).

## Planned file layout

Layout root is `finally`. All paths below are relative to the repository root.

Backend files:
- `finally/backend/pyproject.toml`
- `finally/backend/uv.lock`
- `finally/backend/app/main.py`
- `finally/backend/app/api/__init__.py`
- `finally/backend/app/api/schemas.py`
- `finally/backend/app/api/routes_portfolio.py`
- `finally/backend/app/api/routes_watchlist.py`
- `finally/backend/app/api/routes_chat.py`
- `finally/backend/app/db/__init__.py`
- `finally/backend/app/db/connection.py`
- `finally/backend/app/db/schema.sql`
- `finally/backend/app/db/seed.py`
- `finally/backend/app/market/__init__.py`
- `finally/backend/app/market/base.py`
- `finally/backend/app/market/simulator.py`
- `finally/backend/app/market/massive_client.py`
- `finally/backend/app/market/cache.py`
- `finally/backend/app/market/stream.py`
- `finally/backend/app/market/poller.py`
- `finally/backend/app/portfolio/__init__.py`
- `finally/backend/app/portfolio/repository.py`
- `finally/backend/app/portfolio/engine.py`
- `finally/backend/app/portfolio/snapshots.py`
- `finally/backend/app/llm/__init__.py`
- `finally/backend/app/llm/client.py`
- `finally/backend/app/llm/prompts.py`
- `finally/backend/app/llm/parser.py`
- `finally/backend/app/llm/chat_service.py`
- `finally/backend/tests/test_health.py`
- `finally/backend/tests/test_schema.py`
- `finally/backend/tests/test_market.py`
- `finally/backend/tests/test_portfolio.py`
- `finally/backend/tests/test_portfolio_api.py`
- `finally/backend/tests/test_watchlist_api.py`
- `finally/backend/tests/test_trading_flow.py`
- `finally/backend/tests/test_llm.py`
- `finally/backend/tests/test_api.py`

Frontend files:
- `finally/frontend/package.json`
- `finally/frontend/tsconfig.json`
- `finally/frontend/next.config.js`
- `finally/frontend/next-env.d.ts`
- `finally/frontend/app/layout.tsx`
- `finally/frontend/app/page.tsx`
- `finally/frontend/app/globals.css`
- `finally/frontend/app/polish.css`
- `finally/frontend/components/Header.tsx`
- `finally/frontend/components/Sidebar.tsx`
- `finally/frontend/components/MarketOverview.tsx`
- `finally/frontend/components/Watchlist.tsx`
- `finally/frontend/components/PriceChart.tsx`
- `finally/frontend/components/PortfolioSummary.tsx`
- `finally/frontend/components/TradingPanel.tsx`
- `finally/frontend/components/PositionsTable.tsx`
- `finally/frontend/components/PnlChart.tsx`
- `finally/frontend/components/PortfolioHeatmap.tsx`
- `finally/frontend/components/ChatAssistant.tsx`
- `finally/frontend/components/ChatAssistant.test.tsx`

Frontend styling and assets: styling is plain CSS in `finally/frontend/app/globals.css` and `finally/frontend/app/polish.css`, per docs/specs/frontend-ui.md. No Tailwind configuration, lib/ modules, or public/ assets are listed in SPEC required_files, so none is planned here.

Repository-level and script files:
- `finally/Dockerfile`
- `finally/docker-compose.yml`
- `finally/.env.example`
- `finally/.gitignore`
- `finally/db/.gitkeep`
- `finally/scripts/start_mac.sh`
- `finally/scripts/stop_mac.sh`
- `finally/scripts/start_windows.ps1`
- `finally/scripts/stop_windows.ps1`
- `finally/planning/PLAN.md`

E2E harness files:
- `finally/test/package.json`
- `finally/test/playwright.config.ts`
- `finally/test/docker-compose.test.yml`
- `finally/test/e2e.spec.ts`
- `finally/test/fixtures/base.ts`
- `finally/test/api/helpers.ts`
- `finally/test/pages/dashboard.page.ts`
- `finally/test/pages/watchlist.page.ts`
- `finally/test/pages/trade.page.ts`
- `finally/test/pages/portfolio.page.ts`
- `finally/test/pages/chat.page.ts`
- `finally/test/specs/dashboard.spec.ts`
- `finally/test/specs/watchlist.spec.ts`
- `finally/test/specs/trading.spec.ts`
- `finally/test/specs/portfolio.spec.ts`
- `finally/test/specs/chat.spec.ts`
- `finally/test/specs/sse.spec.ts`
- `finally/test/specs/navigation.spec.ts`
- `finally/test/specs/mvp.spec.ts`

## Module / bead ownership

| File | Owns (exported) | Must not define |
|---|---|---|
| `finally/backend/app/market/base.py` | `class MarketDataProvider` (abstract: `start`, `stop`, `add_ticker`, `remove_ticker`) | Price generation, HTTP calls |
| `finally/backend/app/market/cache.py` | `class PriceCache` (`update`, `get`, `all`) | Provider logic |
| `finally/backend/app/market/simulator.py` | `class SimulatorProvider(MarketDataProvider)` | HTTP calls |
| `finally/backend/app/market/massive_client.py` | `class MassiveProvider(MarketDataProvider)` | GBM math |
| `finally/backend/app/market/stream.py` | `def price_event_stream(cache) -> AsyncIterator[str]` | Routing |
| `finally/backend/app/market/poller.py` | `async def run_market_task(provider, cache)`, 30s snapshot loop helper | Routes |
| `finally/backend/app/db/connection.py` | `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None` | Business rules |
| `finally/backend/app/portfolio/repository.py` | CRUD functions for profile, positions, trades, snapshots, watchlist, chat messages | Validation |
| `finally/backend/app/portfolio/engine.py` | `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult` | SQL statements |
| `finally/backend/app/portfolio/snapshots.py` | `def record_snapshot(repo, cache) -> float` | Trade logic |
| `finally/backend/app/api/schemas.py` | Pydantic models: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`, `WatchlistItem`, `WatchlistAddRequest`, `ChatRequest`, `ChatResponse`, `HealthResponse` | Route handlers |
| `finally/backend/app/llm/parser.py` | `def parse_llm_reply(raw: str) -> ParsedReply` | Network calls |
| `finally/backend/app/llm/client.py` | `async def call_llm(messages) -> str` (LiteLLM, direct HTTP fallback, mock) | Prompt text |

## HTTP + entrypoint integration

Canonical routes (verbatim from SPEC):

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

Entrypoint wiring (`finally/backend/app/main.py`, `def create_app(...) -> FastAPI`):
1. Resolve config from environment (`MASSIVE_API_KEY`, `LLM_MOCK`, `OPENROUTER_API_KEY`, `FRONTEND_OUT_DIR`).
2. Call `init_db` to create the schema and seed defaults if missing. Not wired in `project-foundation`; the call is added by the `database-portfolio-engine` amendment of `finally/backend/app/main.py` as a lazy import inside the startup hook.
3. Build `PriceCache` and select the provider (Massive when the key is non-empty, otherwise simulator). Added by the `core-market-infrastructure` amendment with lazy imports; `project-foundation` does not import `app.market`.
4. Start the background market task and the 30s snapshot task on app startup (`core-market-infrastructure` amendment; snapshot loop wired in `database-portfolio-engine`).
5. Register routers from `finally/backend/app/api/__init__.py`.
6. Mount static export from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"`; `GET /` returns 503 diagnostic if `index.html` is missing.

Server launch command (verbatim from SPEC):

`uvicorn app.main:app --host 0.0.0.0 --port 8010`

## Delivery phases

Phases follow the SPEC delivery contract in dependency order, using the canonical phase IDs verbatim.

### Project Foundation (`project-foundation`, `project-foundation-support`)
Runnable skeleton: FastAPI `uv` project, Next.js static export, SQLite schema and seed, Dockerfile, docker-compose, `.env.example`, start/stop scripts, `/api/health`. Owned by the two Phase 1 phase IDs above; `finally/backend/tests/test_schema.py` is owned by `project-foundation-support`.

### Core Market Infrastructure (`core-market-infrastructure`)


`MarketDataProvider`, GBM simulator, Massive REST client, `PriceCache`, background poller, and `GET /api/stream/prices` SSE.

### Database & Portfolio Engine (`database-portfolio-engine`)
Repository layer (uses the `get_connection`/`init_db` helpers delivered in `project-foundation-support`; `finally/backend/app/db/__init__.py` marks the `db` package), trade engine with buy/sell validation and weighted average cost, 30s and post-trade snapshots, portfolio schemas and routes.

### Watchlist & Market UI (`watchlist-market-ui`)
Watchlist routes and tests, `Header`, `Sidebar`, `MarketOverview`, `Watchlist`, `PriceChart`, and the watchlist page object and spec.

### Portfolio Visualisation & Trading (`portfolio-visualisation-trading`)
`PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap`, trading-flow backend tests, and trade and portfolio page objects and specs.

### AI Trading Assistant (`ai-trading-assistant`)
LLM client, prompt builder, parser, chat service, `POST /api/chat`, `LLM_MOCK=true` mode, `ChatAssistant` with its tests, and the chat page object.

### Application Polish (`application-polish`)
`polish.css`, `.gitignore`, Windows scripts, the composed `page.tsx`, and the chat, SSE, navigation, and MVP specs.

### Testing & Release (`testing-release`)
`planning/PLAN.md`, Playwright config, test Docker harness, remaining page objects, fixtures, API helpers, `finally/backend/tests/test_api.py`, the E2E golden path, and the dashboard spec.


```yaml
delivery_phases:
  - id: project-foundation
    title: "Project Foundation"
    spec_focus: "Project Foundation"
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
    title: "Project Foundation Support"
    spec_focus: "Project Foundation"
    required_files:
      - finally/backend/app/db/connection.py
      - finally/backend/app/db/schema.sql
      - finally/backend/app/db/seed.py
      - finally/backend/tests/test_schema.py
      - finally/frontend/next-env.d.ts
      - finally/Dockerfile
      - finally/docker-compose.yml
      - finally/.env.example
      - finally/scripts/start_mac.sh
      - finally/scripts/stop_mac.sh
    qa_verify_command: 'test -f finally/backend/app/db/connection.py && test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && (cd finally/backend && uv run python -c "import os, tempfile; from app.db.connection import init_db; init_db(os.path.join(tempfile.mkdtemp(), \"finally.db\"))") && (cd finally/backend && uv run pytest tests/test_schema.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)'
    depends_on: [project-foundation]
    file_dependencies:
      finally/backend/tests/test_schema.py: [finally/backend/app/db/connection.py, finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py]
  - id: core-market-infrastructure
    title: "Core Market Infrastructure"
    spec_focus: "Core Market Infrastructure"
    required_files:
      - finally/backend/app/market/__init__.py
      - finally/backend/app/market/base.py
      - finally/backend/app/market/simulator.py
      - finally/backend/app/market/massive_client.py
      - finally/backend/app/market/cache.py
      - finally/backend/app/market/stream.py
      - finally/backend/app/market/poller.py
      - finally/backend/tests/test_market.py
      - finally/backend/uv.lock
    qa_verify_command: 'test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)'
    depends_on: [project-foundation-support]
  - id: database-portfolio-engine
    title: "Database & Portfolio Engine"
    spec_focus: "Database & Portfolio Engine"
    required_files:
      - finally/backend/app/db/__init__.py
      - finally/backend/app/portfolio/__init__.py
      - finally/backend/app/portfolio/repository.py
      - finally/backend/app/portfolio/engine.py
      - finally/backend/app/portfolio/snapshots.py
      - finally/backend/app/api/schemas.py
      - finally/backend/app/api/routes_portfolio.py
      - finally/backend/tests/test_portfolio.py
      - finally/backend/tests/test_portfolio_api.py
      - finally/db/.gitkeep
    qa_verify_command: 'test -f finally/db/.gitkeep && test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)'
    depends_on: [core-market-infrastructure, project-foundation-support]
    file_dependencies:
      finally/backend/app/portfolio/repository.py: [finally/backend/app/db/connection.py, finally/backend/app/db/__init__.py]
  - id: watchlist-market-ui
    title: "Watchlist & Market UI"
    spec_focus: "Watchlist & Market UI"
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
    title: "Portfolio Visualisation & Trading"
    spec_focus: "Portfolio Visualisation & Trading"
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
    title: "AI Trading Assistant"
    spec_focus: "AI Trading Assistant"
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
    title: "Application Polish"
    spec_focus: "Application Polish"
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
    title: "Testing & Release"
    spec_focus: "Testing & Release"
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
    qa_verify_command: 'test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && (cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)'
    depends_on: [application-polish]
```

## Requirements

### project-foundation
FastAPI `uv` project with `create_app(...) -> FastAPI` in `finally/backend/app/main.py` and `GET /api/health` returning `{"status": "ok"}`. Next.js static export (`output: 'export'`) in `finally/frontend/`. `GET /` serves `finally/frontend/out/index.html` and returns 503 with a diagnostic body if the export is missing, never a placeholder. Phase-gating: `finally/backend/app/main.py` imports no DB or market module in this phase, so the phase-1 import check passes without later-phase files. `uv sync` in this phase generates `finally/backend/uv.lock` as a tool output; the lockfile is owned by `core-market-infrastructure`, and the Dockerfile does not depend on it.

### project-foundation-support
SQLite connection and lazy-init helper `init_db` in `finally/backend/app/db/connection.py` (importable as a namespace subpackage, like `app`), SQLite schema in `finally/backend/app/db/schema.sql` and lazy seed in `finally/backend/app/db/seed.py` (user `default` with cash `10000.0`, ten watchlist tickers). Two-stage `finally/Dockerfile`, `finally/docker-compose.yml`, `finally/.env.example`, and macOS start and stop scripts.

### core-market-infrastructure
`MarketDataProvider` in `finally/backend/app/market/base.py`; GBM simulator; Massive REST client; shared `PriceCache`; background poller; `GET /api/stream/prices` SSE emitting named `event: price` frames and unnamed `data:` frames.

### database-portfolio-engine
`finally/backend/app/db/__init__.py` is the package marker for `finally/backend/app/db/`. `finally/db/.gitkeep` (the host-side volume placeholder) is owned by this phase, keeping `project-foundation-support` within the 10-file phase limit. Repository CRUD for all six tables. Market-order trade engine with zero fees, weighted average cost, and no short selling; invalid trades return 4xx and leave state unchanged. Snapshots every 30s and after each trade. Routes `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`.

### watchlist-market-ui
Routes `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, with duplicate adds handled without duplicate rows. Frontend `Header`, `Sidebar`, `MarketOverview`, `Watchlist`, `PriceChart`, plus the watchlist page object and spec.

### portfolio-visualisation-trading
Frontend `PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap` with the spec `data-testid` values. Backend trading-flow tests. Trade and portfolio page objects and specs.

### ai-trading-assistant
`POST /api/chat` via `finally/backend/app/llm/chat_service.py` with live prices and portfolio context. LiteLLM via OpenRouter with direct HTTP fallback. Multi-key parser. Auto-executed trades show `✓ Trade Fill` badges. `LLM_MOCK=true` is deterministic.

### application-polish
`finally/frontend/app/polish.css`, `finally/.gitignore`, Windows start and stop scripts, and `finally/frontend/app/page.tsx` mounting all eight core components. Specs `chat.spec.ts`, `sse.spec.ts`, `navigation.spec.ts`, `mvp.spec.ts`.

### testing-release
`finally/planning/PLAN.md`, Playwright config, Docker test harness, remaining page objects, fixtures, API helpers, `finally/backend/tests/test_api.py`, `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts`. Full pytest and Chromium runs with zero failures and zero skips.

## Unit tests

Backend, under `finally/backend/tests/`:
- `finally/backend/tests/test_health.py` and `finally/backend/tests/test_schema.py`: lazy init, tables, seed data, `/api/health`.
- `finally/backend/tests/test_market.py`: GBM output, Massive response parsing, interface conformance.
- `finally/backend/tests/test_portfolio.py`, `finally/backend/tests/test_portfolio_api.py`, `finally/backend/tests/test_trading_flow.py`: buy and sell math, P&L, rejection of insufficient cash and overselling, snapshot recording.
- `finally/backend/tests/test_watchlist_api.py`: list, add, duplicate handling, remove.
- `finally/backend/tests/test_llm.py` (run with `LLM_MOCK=true`): multi-key parsing, malformed responses, trade validation errors.
- `finally/backend/tests/test_api.py`: status codes, response shapes, error handling.

Frontend, under `finally/frontend/`: `finally/frontend/components/ChatAssistant.test.tsx` covers sanitization and the loading state. Component tests cover price flash, watchlist CRUD, and portfolio calculations.

## Integration and testing

Full-suite verification command:
`(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

`--list` is never acceptable as verification. Backend tests run with `LLM_MOCK=true` wherever LLM behaviour is exercised. The frontend build `(cd finally/frontend && npm run build)` is a gate in every phase that delivers frontend files.

## Docker & Deployment

### Base images and stage contract



The application ships as a single container built by `finally/Dockerfile`, a two-stage build that keeps Node tooling out of the runtime image.

- **Stage 1 (frontend builder): `node:20-slim`.** Copies `finally/frontend/package.json`, runs `npm install --ignore-scripts`, copies the frontend source (`finally/frontend/app`, `finally/frontend/components`, `finally/frontend/next.config.js`, `finally/frontend/tsconfig.json`, `finally/frontend/next-env.d.ts`), and runs `npm run build`. The build writes the static export to `finally/frontend/out/`, which is the only artifact handed to Stage 2.
- **Stage 2 (runtime): `python:3.12-slim`.** Installs the backend with `uv` from `finally/backend/pyproject.toml`, copies `finally/backend/app/` into the image, and copies `finally/frontend/out/` from Stage 1 into the path that `FRONTEND_OUT_DIR` resolves to. The runtime image contains no Node toolchain and no `node_modules`.
- **Exposed port:** `EXPOSE 8010`. The application listens on 8010 inside the container and the host mapping is `-p 8010:8010`.
- Final server command: the runtime stage ends with CMD uvicorn app.main:app --host 0.0.0.0 --port 8010, which is the verbatim SPEC launch command.
- Mandatory Docker acceptance, stated as requirements: base images node:20-slim (frontend builder) and python:3.12-slim (runtime); multi-stage steps are npm install --ignore-scripts plus npm run build in Stage 1, then uv sync and copy of the backend app and static export in Stage 2; EXPOSE 8010; final server CMD is the verbatim SPEC launch command uvicorn app.main:app --host 0.0.0.0 --port 8010.
- **Persistence:** SQLite lives under `/app/db`, mapped to the named volume `finally-data` (`-v finally-data:/app/db`). The host-side placeholder directory `finally/db/` holds `finally/db/.gitkeep` so the path exists in the repository. Deleting the volume resets the database; the lazy `init_db` call recreates the schema and seeds the default user and ten tickers on the next start.
- **Environment:** configuration comes from the env file passed via `--env-file` (template `finally/.env.example`, copied by the operator to a local uncommitted env file). Recognised variables are `MASSIVE_API_KEY`, `OPENROUTER_API_KEY`, `LLM_MOCK`, and `FRONTEND_OUT_DIR`. An empty `MASSIVE_API_KEY` selects the GBM simulator.
- **Compose:** `finally/docker-compose.yml` defines the single `finally` service, builds from `finally/Dockerfile`, publishes `8010:8010`, mounts the `finally-data` volume at `/app/db`, and reads the env file supplied at launch. The test harness in `finally/test/docker-compose.test.yml` reuses the same image with a separate volume so the E2E run starts from a fresh database.
- **Host scripts:** `finally/scripts/start_mac.sh` and `finally/scripts/stop_mac.sh` (macOS) and `finally/scripts/start_windows.ps1` and `finally/scripts/stop_windows.ps1` (Windows) build and run the container with the same volume and port mapping and stop it cleanly.
- **Health:** `GET /api/health` returns `{"status": "ok"}` and is the readiness probe used by the scripts and the Docker healthcheck.
- **Ignored files:** `finally/.gitignore` excludes the operator-local env file created by copying `finally/.env.example`. That local file has no delivered path, no phase owner, and no `required_files` entry, so it is never committed. The same ignore list covers `finally/db/finally.db`, `finally/frontend/out/`, `finally/frontend/node_modules/`, and `finally/backend/.venv/` so secrets and build outputs are never committed.




### Dockerfile (canonical source)

Build context is the repository root. The Dockerfile lives at `finally/Dockerfile`.

```dockerfile
# Stage 1: frontend static export (node:20-slim)
FROM node:20-slim AS frontend-builder
WORKDIR /build/finally/frontend
COPY finally/frontend/package.json ./
RUN npm install --ignore-scripts
COPY finally/frontend/app ./app
COPY finally/frontend/components ./components
COPY finally/frontend/next.config.js finally/frontend/tsconfig.json finally/frontend/next-env.d.ts ./
RUN npm run build

# Stage 2: runtime (python:3.12-slim)
FROM python:3.12-slim AS runtime
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY finally/backend/pyproject.toml ./
RUN uv sync --no-dev
ENV PATH="/app/.venv/bin:$PATH"
COPY finally/backend/app ./app
COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out
ENV FRONTEND_OUT_DIR=/app/frontend/out
RUN mkdir -p /app/db
EXPOSE 8010
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
```

Stage 1 writes the static export to `/build/finally/frontend/out`. Stage 2 copies only that export and the backend package, so no Node toolchain or `node_modules` reaches the runtime image. The server listens on port 8010 (`EXPOSE 8010`), and the CMD is the verbatim SPEC launch command `uvicorn app.main:app --host 0.0.0.0 --port 8010`.

## E2E / integration testing

The Playwright suite lives under `finally/test/` and runs against the running container on `http://localhost:8010`.

- **Config:** `finally/test/playwright.config.ts` defines a single `chromium` project, `baseURL` `http://localhost:8010`, and trace/screenshot capture on failure.
- **Harness:** `finally/test/docker-compose.test.yml` starts the application image with a fresh `finally-data` volume, so every E2E run begins from the default `$10,000` seed and the ten default tickers. Teardown removes the volume so state never leaks between runs.
- **Fixtures and helpers:** `finally/test/fixtures/base.ts` provides a page fixture that waits for the SSE connection status indicator to report connected before each test. `finally/test/api/helpers.ts` wraps the canonical REST routes (`GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, `POST /api/chat`) so specs can seed or verify state through the API without depending on UI ordering.
- **Page objects:** `finally/test/pages/dashboard.page.ts`, `finally/test/pages/watchlist.page.ts`, `finally/test/pages/trade.page.ts`, `finally/test/pages/portfolio.page.ts`, and `finally/test/pages/chat.page.ts` expose locators keyed on the `data-testid` and `aria-label` values from the frontend specification.
- **Specs:** `finally/test/specs/dashboard.spec.ts` (first load shows the `FinAlly` heading, `$10,000` cash, connection indicator, and ten tickers), `finally/test/specs/watchlist.spec.ts` (add and remove a ticker through the UI and verify the API state), `finally/test/specs/trading.spec.ts` (buy and sell through the trade panel, verifying cash, positions and P&L change), `finally/test/specs/portfolio.spec.ts` (summary, positions table, heatmap and P&L chart render real values), `finally/test/specs/chat.spec.ts` (send a message with `LLM_MOCK=true`, verify clean text and a `✓ Trade Fill` badge after an auto-executed trade), `finally/test/specs/sse.spec.ts` (price cells change over time and the stream reconnects after a forced disconnect), `finally/test/specs/navigation.spec.ts` (all eight core components are mounted and the page has no console or asset 404 errors), and `finally/test/specs/mvp.spec.ts` (end-to-end user journey covering the acceptance criteria).
- **Top-level E2E:** `finally/test/e2e.spec.ts` runs the golden path: load the dashboard, buy a position, watch it appear in the positions table and heatmap, sell it, and confirm the P&L history snapshot advances.
- **Interaction rule:** every interactive assertion performs a real click, submit or type action and then asserts a DOM or API state change. Static page-load checks alone are not accepted for interactive features.
- **Content rule:** assertions check rendered values (`$10,000`, ticker symbols, numeric prices), not only element presence.
- **Backend tests in the same gate:** `(cd finally/backend && uv run pytest -q)`, with `LLM_MOCK=true` set for every LLM-exercising test (`finally/backend/tests/test_llm.py`, `finally/backend/tests/test_api.py`).

## Acceptance mapping

| SPEC acceptance criterion | Architecture element that satisfies it |
|---|---|
| 1. Real dashboard on first load | `create_app` mounts `finally/frontend/out/` from `FRONTEND_OUT_DIR`; `GET /` serves `index.html` or returns 503 diagnostic; `finally/frontend/app/page.tsx` composes all eight core components; `finally/test/specs/dashboard.spec.ts` checks rendered content. |
| 2. Live streaming market data | `finally/backend/app/market/base.py` interface with `SimulatorProvider` (`finally/backend/app/market/simulator.py`) and `MassiveProvider` (`finally/backend/app/market/massive_client.py`) selected by `MASSIVE_API_KEY`; shared `PriceCache` (`finally/backend/app/market/cache.py`); `GET /api/stream/prices` via `finally/backend/app/market/stream.py`; flash animations in `finally/frontend/components/Watchlist.tsx`; reconnection verified in `finally/test/specs/sse.spec.ts`. |
| 3. Instant simulated trading and watchlist CRUD | `execute_trade` in `finally/backend/app/portfolio/engine.py` (zero fees, weighted average cost, no short selling, 4xx on rejection); persistence through `finally/backend/app/portfolio/repository.py` into `finally/db/finally.db`; routes `POST /api/portfolio/trade` and `GET`/`POST`/`DELETE` `/api/watchlist` in `finally/backend/app/api/`; verified by `finally/backend/tests/test_trading_flow.py` and `finally/test/specs/trading.spec.ts`. |
| 4. Agentic AI copilot | `POST /api/chat` in `finally/backend/app/api/routes_chat.py` delegating to `finally/backend/app/llm/chat_service.py`; prompt builder in `finally/backend/app/llm/prompts.py` injects live prices and portfolio; `finally/backend/app/llm/parser.py` guarantees clean text; `finally/backend/app/llm/client.py` tries LiteLLM then direct OpenRouter HTTP; `LLM_MOCK=true` is deterministic; verified by `finally/backend/tests/test_llm.py` and `finally/test/specs/chat.spec.ts`. |
| 5. Verified end-to-end | Backend gate `(cd finally/backend && uv run pytest -q)`, frontend build gate `(cd finally/frontend && npm run build)` in every frontend-delivering phase, and Chromium gate `(cd finally/test && npx playwright test --project=chromium)` with zero failures and zero skips. |

Phase ordering in `## Delivery phases` follows the SPEC dependency graph, so each acceptance criterion is first buildable at the phase that introduces its files and is fully verified by `testing-release`.
