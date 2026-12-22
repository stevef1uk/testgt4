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
- `finally/backend/app/api/routes_stream.py`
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
- `finally/backend/tests/test_llm.py` (run with `LLM_MOCK=true`): multi-key parsing (reply, response, message, content, action, error, suggestion); action-shaped JSON converted to a confirmation string; stringified JSON unwrapped; malformed responses; the injected-completion path (a completion embedding a JSON object inside prose); live prices present in prompts; mock determinism; trade validation errors surfaced in `actions`; POST /api/chat returns 200 with `reply` and `actions`; empty message returns 422.
- `finally/backend/tests/test_api.py`

Frontend files:
- `finally/frontend/package.json`
- `finally/frontend/tsconfig.json`
- `finally/frontend/next.config.js`
- `finally/frontend/postcss.config.mjs`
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

Frontend styling and assets: styling uses Tailwind CSS v4 with a custom dark theme, as required by docs/specs/frontend-ui.md. project-foundation creates plain CSS in `finally/frontend/app/globals.css`; application-polish amends that file to import Tailwind and define the dark theme tokens (backgrounds near #0d1117, muted slate borders, accent #ecad0a, blue #209dd7, purple #753991 for submit buttons) in an @theme block, and adds `finally/frontend/postcss.config.mjs` registering the Tailwind PostCSS plugin so the production build compiles utilities such as border-slate-800, bg-slate-900/90 and rounded-xl. `finally/frontend/app/polish.css` holds price flash keyframes and scrollbars. Tailwind and PostCSS are declared as dev dependencies in `finally/frontend/package.json`; no separate Tailwind config file is required with v4.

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
| `finally/backend/app/market/__init__.py` | `def select_provider(cache, env) -> MarketDataProvider` (returns `MassiveProvider` when `MASSIVE_API_KEY` is non-empty, else `SimulatorProvider`) | Routes, FastAPI startup wiring |
| `finally/backend/app/api/routes_stream.py` | `router` (FastAPI `APIRouter`) with `GET /api/stream/prices` returning `StreamingResponse(price_event_stream(cache), media_type="text/event-stream")`; cache read from `request.app.state.price_cache` | GBM math, provider logic |
| `finally/backend/app/db/connection.py` | `def get_connection(path) -> sqlite3.Connection`, `def init_db(path) -> None` | Business rules |
| `finally/backend/app/portfolio/repository.py` | CRUD functions for profile, positions, trades, snapshots, watchlist, chat messages | Validation |
| `finally/backend/app/portfolio/engine.py` | `def execute_trade(repo, cache, ticker, quantity, side) -> TradeResult` | SQL statements |
| `finally/backend/app/portfolio/snapshots.py` | `def record_snapshot(repo, cache) -> float` | Trade logic |
| `finally/backend/app/api/schemas.py` | Pydantic models: `TradeRequest`, `TradeResponse`, `PortfolioResponse`, `HistoryResponse`, `WatchlistItem`, `WatchlistAddRequest`, `ChatRequest`, `ChatResponse`, `HealthResponse` | Route handlers |
| `finally/backend/app/llm/parser.py` | `def clean_reply(raw: str | None) -> str` (plain-text cleaner, validated); `def parse_structured_reply(raw: str | None) -> ParsedReply` (multi-key JSON extraction of `reply`, `response`, `message`, `content`, `action`, `error`, `suggestion` plus optional `trade` and `watchlist` actions; never returns raw JSON text) | Network calls, execution of trades |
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

Chat response contract (`finally/backend/app/api/schemas.py`, `ChatResponse`): `{"reply": str, "actions": [{"type": "trade"|"watchlist", "ok": bool, "detail": str, "ticker": str, "side": str|null, "quantity": int|null}]}`. Request contract: `{"message": str}` with optional `history`.

Entrypoint wiring (`finally/backend/app/main.py`, `def create_app(...) -> FastAPI`):
1. Resolve config from environment (`MASSIVE_API_KEY`, `LLM_MOCK`, `OPENROUTER_API_KEY`, `FRONTEND_OUT_DIR`).
2. Call `init_db` at startup: owned by `database-portfolio-engine`. That phase amends the existing `finally/backend/app/main.py` lifespan hook with a lazy import of `app.db.connection` inside the hook only, calls `init_db(path)` (lazy SQLite schema and seed) before the first request is served, and attaches the repository to `app.state`. `project-foundation` imports no `app.db` module, so its import check is unaffected; `project-foundation-support` tests read `schema.sql` directly and do not depend on this wiring.
3. Provider selection (`PriceCache` construction and Massive-vs-simulator choice from `MASSIVE_API_KEY`): owned by `core-market-infrastructure`: `finally/backend/app/market/__init__.py` exports `select_provider(cache, env)`, and `create_app` creates one `PriceCache` in `app.state.price_cache` and selects `MassiveProvider` when `MASSIVE_API_KEY` is non-empty, otherwise `SimulatorProvider`. That phase amends the existing `finally/backend/app/main.py` with lazy imports inside the lifespan hook only; `project-foundation` itself imports no `app.market` module, so its import check is unaffected.
4. Background market task and 30s snapshot task on app startup. The market task is owned by `core-market-infrastructure`: the lifespan hook lazily imports `app.market.poller`, calls `asyncio.create_task(run_market_task(provider, cache))` on startup, and stops the provider on shutdown. The 30s snapshot task is owned by `database-portfolio-engine`: the same lifespan hook lazily imports `app.portfolio.snapshots.record_snapshot`, starts an asyncio loop that calls `record_snapshot(repo, cache)` every 30 seconds, and cancels that task on shutdown. Post-trade snapshots are taken inside `execute_trade`. Both amendments are lazy imports inside the lifespan hook, so no import-time dependency on `app.db` or `app.portfolio` is added to `finally/backend/app/main.py`.
5. Register routers from `finally/backend/app/api/__init__.py`. In `project-foundation` that file defines only `router` and the `GET /api/health` route and must NOT import `app.api.routes_stream`, which is delivered later. `core-market-infrastructure` amends the same file to import `routes_stream.router` and call `router.include_router(stream_router)` (`GET /api/stream/prices`).
6. Mount static export from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"`; `GET /` returns 503 diagnostic if `index.html` is missing.

Server launch command (verbatim from SPEC):

`uvicorn app.main:app --host 0.0.0.0 --port 8010`

## Delivery phases

Phases follow the SPEC delivery contract in dependency order, using the canonical phase IDs verbatim.

#### Project Foundation (`project-foundation`)
Runnable skeleton: FastAPI `uv` project with `create_app` in `finally/backend/app/main.py`, `GET /api/health` defined in `finally/backend/app/api/__init__.py` (this phase's version of that file imports no `app.api.routes_stream` or other future-phase module), Next.js static export skeleton in `finally/frontend/`, and `GET /` serving the export or a 503 diagnostic. Owned by `project-foundation` only. Its `finally/backend/app/api/__init__.py` must not import `routes_stream`; the validated cached snippet that imports it is superseded for this phase, and the `routes_stream` import is added later by `core-market-infrastructure`. The phase gate asserts this with `! grep -q routes_stream finally/backend/app/api/__init__.py`.

#### Project Foundation Support (`project-foundation-support`)
SQLite schema and lazy seed (`finally/backend/app/db/schema.sql`, `finally/backend/app/db/seed.py`), `finally/backend/tests/test_schema.py`, two-stage `finally/Dockerfile`, `finally/docker-compose.yml`, `finally/frontend/next-env.d.ts` (generated by the Next.js build), macOS start and stop scripts, the `finally/.env.example` environment template, and the host volume placeholder `finally/db/.gitkeep`, which this phase owns as a required file (listed in its `required_files` and verified by its `qa_verify_command`; the `finally/backend/uv.lock` lockfile is generated by `uv sync` in `project-foundation` and is owned as a required file by `core-market-infrastructure`). Depends on `project-foundation`.

#### Core Market Infrastructure (`core-market-infrastructure`)
Depends on `project-foundation-support`. Delivers `MarketDataProvider`, GBM simulator, Massive REST client, `PriceCache`, background poller, the `GET /api/stream/prices` SSE route in `finally/backend/app/api/routes_stream.py`, and the amendment of `finally/backend/app/api/__init__.py` that imports `routes_stream.router` and includes it (this import was deliberately removed from the project-foundation version of that file), env-driven provider selection (`select_provider`), and the lifespan startup wiring of the background market task in `finally/backend/app/main.py`.

#### Database & Portfolio Engine (`database-portfolio-engine`)
Repository layer (uses the `get_connection`/`init_db` helpers in `finally/backend/app/db/connection.py`, delivered in this phase; `finally/backend/app/db/__init__.py` marks the `db` package), trade engine with buy/sell validation and weighted average cost, 30s and post-trade snapshots, portfolio schemas and routes.

#### Watchlist & Market UI (`watchlist-market-ui`)
Watchlist routes and tests, `Header`, `Sidebar`, `MarketOverview`, `Watchlist`, `PriceChart`, and the watchlist page object and spec.

#### Portfolio Visualisation & Trading (`portfolio-visualisation-trading`)
`PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap`, trading-flow backend tests, and trade and portfolio page objects and specs.

#### AI Trading Assistant (`ai-trading-assistant`)
LLM client, prompt builder, parser, chat service, `POST /api/chat`, `LLM_MOCK=true` mode, `ChatAssistant` with its tests, and the chat page object.

#### Application Polish (`application-polish`)
`finally/frontend/app/polish.css`, `finally/.gitignore`, Windows scripts, the composed `finally/frontend/app/page.tsx`, and the chat, SSE, navigation, and MVP specs.

#### Testing & Release (`testing-release`)
`finally/planning/PLAN.md`, Playwright config, test Docker harness, remaining page objects, fixtures, API helpers, `finally/backend/tests/test_api.py`, the E2E golden path, and the dashboard spec.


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
    qa_verify_command: 'test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && ! grep -q routes_stream finally/backend/app/api/__init__.py && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)'
    depends_on: []
  - id: project-foundation-support
    title: "Project Foundation Support"
    spec_focus: "Project Foundation"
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
    qa_verify_command: 'test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && test -f finally/frontend/next-env.d.ts && (cd finally/backend && uv run pytest tests/test_schema.py -q)'
    depends_on: [project-foundation]
    file_dependencies:
      finally/Dockerfile: [finally/backend/pyproject.toml, finally/backend/app/main.py]
      finally/backend/tests/test_schema.py: [finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py]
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
      - finally/backend/app/api/routes_stream.py
      - finally/backend/tests/test_market.py
      - finally/backend/uv.lock
    qa_verify_command: 'test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && test -f finally/backend/app/api/routes_stream.py && grep -q "routes_stream" finally/backend/app/api/__init__.py && (cd finally/backend && uv run pytest tests/test_market.py -q)'
    depends_on: [project-foundation-support]
    file_dependencies:
      finally/backend/app/api/routes_stream.py: [finally/backend/app/market/stream.py, finally/backend/app/market/cache.py]
      finally/backend/app/market/__init__.py: [finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/poller.py, finally/backend/app/market/cache.py]
  - id: database-portfolio-engine
    title: "Database & Portfolio Engine"
    spec_focus: "Database & Portfolio Engine"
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
    qa_verify_command: 'grep -q "init_db" finally/backend/app/main.py && grep -q "record_snapshot" finally/backend/app/main.py && test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)'
    depends_on: [core-market-infrastructure]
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
    file_dependencies:
      finally/test/specs/watchlist.spec.ts: [finally/test/pages/watchlist.page.ts, finally/test/package.json]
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
      - finally/frontend/postcss.config.mjs
      - finally/.gitignore
      - finally/frontend/app/page.tsx
      - finally/scripts/start_windows.ps1
      - finally/scripts/stop_windows.ps1
      - finally/test/specs/chat.spec.ts
      - finally/test/specs/sse.spec.ts
      - finally/test/specs/navigation.spec.ts
      - finally/test/specs/mvp.spec.ts
    qa_verify_command: 'test -f finally/frontend/app/polish.css && test -f finally/frontend/postcss.config.mjs && test -f finally/.gitignore && test -f finally/frontend/app/page.tsx && test -f finally/scripts/start_windows.ps1 && test -f finally/scripts/stop_windows.ps1 && test -f finally/test/specs/chat.spec.ts && test -f finally/test/specs/sse.spec.ts && test -f finally/test/specs/navigation.spec.ts && test -f finally/test/specs/mvp.spec.ts && (for c in Header Sidebar Watchlist MarketOverview PriceChart PortfolioSummary PositionsTable PortfolioHeatmap PnlChart TradingPanel ChatAssistant; do grep -q "<$c" finally/frontend/app/page.tsx || exit 1; done) && (cd finally/frontend && npm run build)'
    depends_on: [ai-trading-assistant]
    file_dependencies:
      finally/frontend/postcss.config.mjs: [finally/frontend/package.json]
      finally/frontend/app/page.tsx: [finally/frontend/components/Header.tsx, finally/frontend/components/Sidebar.tsx, finally/frontend/components/Watchlist.tsx, finally/frontend/components/MarketOverview.tsx, finally/frontend/components/PriceChart.tsx, finally/frontend/components/PortfolioSummary.tsx, finally/frontend/components/PositionsTable.tsx, finally/frontend/components/TradingPanel.tsx, finally/frontend/components/PortfolioHeatmap.tsx, finally/frontend/components/PnlChart.tsx, finally/frontend/components/ChatAssistant.tsx]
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
    file_dependencies:
      finally/test/specs/dashboard.spec.ts: [finally/test/package.json]
      finally/test/e2e.spec.ts: [finally/test/fixtures/base.ts, finally/test/api/helpers.ts]
```

## Requirements

### project-foundation
Shared-file note: `finally/frontend/app/page.tsx` is created as a skeleton in this phase (project-foundation) and modified again in application-polish to mount all eleven UI modules. This phase accepts the skeleton via its `npm run build` gate; application-polish accepts the composed page via its grep gate and build.
FastAPI `uv` project with `create_app(...) -> FastAPI` in `finally/backend/app/main.py` and `GET /api/health` returning `{"status": "ok"}`. Next.js static export (`output: 'export'`) in `finally/frontend/`. `GET /` serves `finally/frontend/out/index.html` and returns 503 with a diagnostic body if the export is missing, never a placeholder. Phase-gating: `finally/backend/app/main.py` imports no DB or market module in this phase, so the phase-1 import check passes without later-phase files. `uv sync` in this phase generates `finally/backend/uv.lock` as a tool output; the lockfile is generated by this phase's `uv sync` gate and is not a `required_files` entry (10-file limit); its generation is verified by the successful `uv sync` step in this phase's `qa_verify_command` (no separate `uv.lock` file check, since it is not a `required_files` entry), and it is consumed as a build input by `finally/Dockerfile` in `project-foundation-support` (available because this phase's gate produces it).

### project-foundation-support
SQLite schema in `finally/backend/app/db/schema.sql` and lazy seed in `finally/backend/app/db/seed.py` (user `default` with cash `10000.0`, ten watchlist tickers). `finally/backend/tests/test_schema.py` must read `finally/backend/app/db/schema.sql` directly through the standard `sqlite3` module and must not import `finally/backend/app/db/connection.py`, which is delivered later by database-portfolio-engine; `finally/backend/app/db/seed.py` must likewise not import it. Two-stage `finally/Dockerfile`, `finally/docker-compose.yml`, `finally/frontend/next-env.d.ts` (generated by the Next.js build), macOS start and stop scripts, the `finally/.env.example` environment template. The Dockerfile's `finally/backend/uv.lock` COPY input is generated by `uv sync` in `project-foundation` and is owned as a required file of `core-market-infrastructure`; it is a tool output, not a prerequisite gate of this phase. Next.js generates `finally/frontend/next-env.d.ts` during `next build` as a tool output; it is not a handwritten file; it is owned by project-foundation-support as a generated required_file gate, and its existence is checked after `npm run build` in that phase's verification command.

### core-market-infrastructure
`MarketDataProvider` in `finally/backend/app/market/base.py`; GBM simulator; Massive REST client; shared `PriceCache`; background poller; `GET /api/stream/prices` SSE emitting named `event: price` frames and unnamed `data:` frames, implemented by `finally/backend/app/api/routes_stream.py` (`router`, registered from `finally/backend/app/api/__init__.py`). Env-driven provider selection is `select_provider` in `finally/backend/app/market/__init__.py`; the lifespan wiring in `finally/backend/app/main.py` creates `app.state.price_cache` and starts the background market task. Behavioural acceptance in `finally/backend/tests/test_market.py`: with `MASSIVE_API_KEY` unset the simulator is selected and a TestClient request to `GET /api/stream/prices` receives at least one `event: price` frame plus an unnamed `data:` frame whose JSON carries ticker, price, previous_price, change, change_percent, timestamp and direction; with a non-empty key `MassiveProvider` is selected (no network call in the test). Also owns the lockfile `finally/backend/uv.lock` as a required file (generated by `uv sync` in `project-foundation`).

### database-portfolio-engine
`finally/backend/app/db/__init__.py` is the package marker for `finally/backend/app/db/`. `finally/backend/app/db/connection.py` (`get_connection`, `init_db`) is owned by this phase, as in SPEC. `finally/db/.gitkeep` (host-side volume placeholder) is owned by `project-foundation-support`. Repository CRUD for all six tables. Market-order trade engine with zero fees, weighted average cost, and no short selling; invalid trades return 4xx and leave state unchanged. Snapshots every 30s and after each trade. Startup wiring of `init_db` and the 30s snapshot loop in the `finally/backend/app/main.py` lifespan hook is owned by this phase (HTTP + entrypoint integration, items 2 and 4). Routes `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`.

### watchlist-market-ui
Routes `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, with duplicate adds handled without duplicate rows. Frontend `Header`, `Sidebar`, `MarketOverview`, `Watchlist`, `PriceChart`, plus the watchlist page object and spec. Its Chromium execution is verified by testing-release, which owns `finally/test/playwright.config.ts` (10-file limit for this phase).

### portfolio-visualisation-trading
Frontend `PortfolioSummary`, `TradingPanel`, `PositionsTable`, `PnlChart`, `PortfolioHeatmap` with the spec `data-testid` values. Backend trading-flow tests. Trade and portfolio page objects and specs.

### ai-trading-assistant
`POST /api/chat` via `finally/backend/app/llm/chat_service.py` with live prices and portfolio context. LiteLLM via OpenRouter with direct HTTP fallback. Multi-key parser (`parse_structured_reply`). Auto-execution is required by SPEC sections 2 and 6: `chat_service.apply_actions` runs every `trade` returned by the LLM through `execute_trade` with no confirmation step and applies watchlist add/remove actions through the repository. The response is `ChatResponse` with `reply` and `actions`. Concrete acceptance assertions, in `finally/backend/tests/test_llm.py` with LLM_MOCK=true: (A) message "buy 1 AAPL" returns HTTP 200 with one action of type trade, ok true, ticker AAPL, side buy, quantity 1, and a follow-up GET /api/portfolio shows an AAPL position of quantity 1 with cash reduced by the fill price; (B) message "sell 1 AAPL" with no holdings returns HTTP 200 with an action ok false whose detail names the rejection (no short selling), and cash and positions are unchanged; (C) a buy that exceeds available cash returns ok false with an insufficient-cash detail and no state change; (D) a watchlist add action for PYPL persists so GET /api/watchlist includes PYPL, and a remove action deletes it; (E) the assistant row in `chat_messages` stores the executed actions JSON; (F) the prompt passed to the LLM client contains the live price string for each watchlist ticker, for example AAPL ($190.50); (G) mock determinism: identical messages return identical reply and actions, a message containing buy yields the single buy trade above, a message containing sell yields a sell of 1 AAPL, and other messages yield an empty actions list. An empty message returns 422. Frontend: ChatAssistant renders each executed trade as a "Trade Fill" badge and each failed action as an inline error with role="alert"; raw JSON never renders in a bubble. `finally/test/specs/chat.spec.ts` must type "buy 1 AAPL" into the Chat message input, click Send, and assert the Trade Fill badge and an updated cash value.

### application-polish
Shared-file note: `finally/frontend/app/page.tsx` already exists from project-foundation; this phase replaces it with the composed page that mounts Header, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, TradingPanel and ChatAssistant, with the remaining modules mounted per the frontend-ui spec.
`finally/frontend/app/polish.css`, `finally/frontend/postcss.config.mjs` (Tailwind PostCSS wiring; moved here to keep the support phase within the 10-file limit), `finally/.gitignore`, Windows start and stop scripts, and `finally/frontend/app/page.tsx` mounting all eleven UI modules (Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, ChatAssistant). Specs `finally/test/specs/chat.spec.ts`, `finally/test/specs/sse.spec.ts`, `finally/test/specs/navigation.spec.ts`, `finally/test/specs/mvp.spec.ts`.

### testing-release
`finally/planning/PLAN.md`, Playwright config, Docker test harness, remaining page objects, fixtures, API helpers, `finally/backend/tests/test_api.py`, `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts`. Full pytest and Chromium runs with zero failures and zero skips.

## Unit tests

Backend, under `finally/backend/tests/`:
- `finally/backend/tests/test_health.py` and `finally/backend/tests/test_schema.py`: lazy init, tables, seed data, `/api/health`.
- `finally/backend/tests/test_market.py`: GBM output, Massive response parsing, interface conformance.
- `finally/backend/tests/test_portfolio.py`, `finally/backend/tests/test_portfolio_api.py`, `finally/backend/tests/test_trading_flow.py`: buy and sell math, P&L, rejection of insufficient cash and overselling, snapshot recording.
- `finally/backend/tests/test_watchlist_api.py`: list, add, duplicate handling, remove.
- `finally/backend/tests/test_llm.py` (run with `LLM_MOCK=true`): multi-key parsing (reply, response, message, content, action, error, suggestion); action-shaped JSON converted to a confirmation string; stringified JSON unwrapped; malformed responses; the injected-completion path (a completion embedding a JSON object inside prose); live prices present in prompts; mock determinism; trade validation errors surfaced in `actions`; POST /api/chat returns 200 with `reply` and `actions`; empty message returns 422.
- `finally/backend/tests/test_api.py`: status codes, response shapes, error handling.

Frontend, under `finally/frontend/`: `finally/frontend/components/ChatAssistant.test.tsx` covers sanitization and the loading state. Price flash, watchlist CRUD and portfolio calculations have no planned component test files; they are verified by the backend trading-flow tests and the Playwright specs in `finally/test/specs/`.

## Integration and testing

Full-suite verification command:
`(cd finally/backend && LLM_MOCK=true uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`

`--list` is never acceptable as verification. Backend tests run with `LLM_MOCK=true` wherever LLM behaviour is exercised. The frontend build `(cd finally/frontend && npm run build)` is a gate in every phase that delivers frontend files.

## Docker & Deployment

The application ships as one container built from `finally/Dockerfile`. The build context is the repository root, and the image is run with `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally`.

Base images:
- Stage 1 (frontend builder): `node:20-slim`
- Stage 2 (runtime): `python:3.12-slim`

Multi-stage build steps:
1. Stage 1 `frontend-builder` (`node:20-slim`): copies the whole `finally/frontend/` source tree with `COPY finally/frontend/ ./` (manifest, tsconfig, next config, `next-env.d.ts`, `app/`, and whichever `components/` files exist at build time, so no later-phase component path is named as a COPY input); runs `npm install --ignore-scripts && npm run build`; the static export is written to `/build/finally/frontend/out`.
2. Stage 2 runtime (`python:3.12-slim`): installs `uv`; copies `finally/backend/pyproject.toml`, `finally/backend/uv.lock`, and `finally/backend/app/`; runs `uv sync --no-dev`; copies the export with `COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out`.
3. The `/app/frontend/out` handoff matches the default `FRONTEND_OUT_DIR` resolution `parents[2] / "frontend" / "out"` used by `finally/backend/app/main.py`, so `GET /` serves the real dashboard with no placeholder.

Docker COPY inputs are limited to paths that exist when `finally/Dockerfile` is delivered in `project-foundation-support`. The frontend is copied as a directory (`finally/frontend/`), so component files delivered later by `watchlist-market-ui` and `portfolio-visualisation-trading` (for example `finally/frontend/components/Header.tsx`) are included without being named, and no component path is a COPY input before its owning phase. The `finally/backend/uv.lock` lockfile is a tool output of `uv sync` in project-foundation and is copied with `finally/backend/pyproject.toml`; the image itself is exercised by `finally/test/docker-compose.test.yml` in testing-release, not by the project-foundation-support gate.

Exposed port: `EXPOSE 8010`, published on the host as `-p 8010:8010`.

Virtual environment: Stage 2 runs `uv sync --no-dev`, which installs the locked dependencies, including `uvicorn`, into the project virtual environment at `/app/backend/.venv`. The Dockerfile sets `ENV PATH="/app/backend/.venv/bin:${PATH}"` before `EXPOSE` and the ENTRYPOINT, so the bare `uvicorn` executable resolves at container start without a `uv run` wrapper. The launch command itself is unchanged.

Server entrypoint: the Dockerfile uses `ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]` and no separate `CMD`, so the container runs the SPEC launch command `uvicorn app.main:app --host 0.0.0.0 --port 8010` verbatim.

```dockerfile
# Stage 1: frontend builder (node:20-slim)
FROM node:20-slim AS frontend-builder
WORKDIR /build/finally/frontend
COPY finally/frontend/ ./
RUN npm install --ignore-scripts && npm run build

# Stage 2: runtime (python:3.12-slim)
FROM python:3.12-slim
RUN pip install --no-cache-dir uv
WORKDIR /app/backend
COPY finally/backend/pyproject.toml finally/backend/uv.lock ./
COPY finally/backend/app ./app
RUN uv sync --no-dev
COPY --from=frontend-builder /build/finally/frontend/out /app/frontend/out
ENV PATH="/app/backend/.venv/bin:${PATH}"
EXPOSE 8010
ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
```

## E2E / integration testing

The Playwright suite lives under `finally/test/` and runs against the running container on `http://localhost:8010`.

- **Config:** `finally/test/playwright.config.ts` defines a single `chromium` project, `baseURL` `http://localhost:8010`, and trace/screenshot capture on failure. Its `webServer` entry runs from the config directory with `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010`, health-checked at `http://127.0.0.1:8010/api/health`, so the `testing-release` verification command is self-contained. `reuseExistingServer` is `!process.env.CI`, matching SPEC, and the backend serves the freshly built `finally/frontend/out/` export.
- **Harness:** `finally/test/docker-compose.test.yml` starts the application image with a fresh `finally-data` volume, so every E2E run begins from the default `$10,000` seed and the ten default tickers. Teardown removes the volume so state never leaks between runs.
- **Fixtures and helpers:** `finally/test/fixtures/base.ts` provides a page fixture that waits for the SSE connection status indicator to report connected before each test. `finally/test/api/helpers.ts` wraps the canonical REST routes (`GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, `POST /api/chat`) so specs can seed or verify state through the API without depending on UI ordering. Only testing-release specs may import `finally/test/api/helpers.ts`; the watchlist-market-ui spec uses inline Playwright request calls.
- **Page objects:** `finally/test/pages/dashboard.page.ts`, `finally/test/pages/watchlist.page.ts`, `finally/test/pages/trade.page.ts`, `finally/test/pages/portfolio.page.ts`, and `finally/test/pages/chat.page.ts` expose locators keyed on the `data-testid` and `aria-label` values from the frontend specification.
- **Specs:** `finally/test/specs/dashboard.spec.ts` (first load shows the `FinAlly` heading, `$10,000` cash, connection indicator, and ten tickers), `finally/test/specs/watchlist.spec.ts` (add and remove a ticker through the UI and verify the API state via `page.request` against `GET /api/watchlist`; it must not import `finally/test/api/helpers.ts`, which is owned by testing-release), `finally/test/specs/trading.spec.ts` (buy and sell through the trade panel, verifying cash, positions and P&L change), `finally/test/specs/portfolio.spec.ts` (summary, positions table, heatmap and P&L chart render real values), `finally/test/specs/chat.spec.ts` (send a message with `LLM_MOCK=true`, verify clean text and a `✓ Trade Fill` badge after an auto-executed trade), `finally/test/specs/sse.spec.ts` (price cells change over time and the stream reconnects after a forced disconnect), `finally/test/specs/navigation.spec.ts` (all eleven UI modules are mounted and the page has no console or asset 404 errors), and `finally/test/specs/mvp.spec.ts` (end-to-end user journey covering the acceptance criteria).
- **Top-level E2E:** `finally/test/e2e.spec.ts` runs the golden path: load the dashboard, buy a position, watch it appear in the positions table and heatmap, sell it, and confirm the P&L history snapshot advances.
- **Interaction rule:** every interactive assertion performs a real click, submit or type action and then asserts a DOM or API state change. Static page-load checks alone are not accepted for interactive features.
- **Content rule:** assertions check rendered values (`$10,000`, ticker symbols, numeric prices), not only element presence.
- **Backend tests in the same gate:** `(cd finally/backend && uv run pytest -q)`, with `LLM_MOCK=true` set for every LLM-exercising test (`finally/backend/tests/test_llm.py`, `finally/backend/tests/test_api.py`).

## Acceptance mapping

| SPEC acceptance criterion | Architecture element that satisfies it |
|---|---|
| 1. Real dashboard on first load | `create_app` mounts `finally/frontend/out/` from `FRONTEND_OUT_DIR`; `GET /` serves `index.html` or returns 503 diagnostic; `finally/frontend/app/page.tsx` composes all eleven UI modules; `finally/test/specs/dashboard.spec.ts` checks rendered content. |
| 2. Live streaming market data | `finally/backend/app/market/base.py` interface with `SimulatorProvider` (`finally/backend/app/market/simulator.py`) and `MassiveProvider` (`finally/backend/app/market/massive_client.py`) selected by `MASSIVE_API_KEY`; shared `PriceCache` (`finally/backend/app/market/cache.py`); `GET /api/stream/prices` route in `finally/backend/app/api/routes_stream.py` over `finally/backend/app/market/stream.py`, provider selection via `select_provider` in `finally/backend/app/market/__init__.py`, lifespan startup in `finally/backend/app/main.py`; flash animations in `finally/frontend/components/Watchlist.tsx`; reconnection verified in `finally/test/specs/sse.spec.ts`. |
| 3. Instant simulated trading and watchlist CRUD | `execute_trade` in `finally/backend/app/portfolio/engine.py` (zero fees, weighted average cost, no short selling, 4xx on rejection); persistence through `finally/backend/app/portfolio/repository.py` into `finally/db/finally.db`; routes `POST /api/portfolio/trade` in `finally/backend/app/api/routes_portfolio.py` and `GET /api/watchlist`, `POST /api/watchlist` and `DELETE /api/watchlist/{ticker}` in `finally/backend/app/api/routes_watchlist.py`; verified by `finally/backend/tests/test_trading_flow.py` and `finally/test/specs/trading.spec.ts`. |
| 4. Agentic AI copilot | `POST /api/chat` in `finally/backend/app/api/routes_chat.py` delegating to `finally/backend/app/llm/chat_service.py`; prompt builder in `finally/backend/app/llm/prompts.py` injects live prices and portfolio; `finally/backend/app/llm/parser.py` guarantees clean text; `finally/backend/app/llm/client.py` tries LiteLLM then direct OpenRouter HTTP; `LLM_MOCK=true` is deterministic; verified by `finally/backend/tests/test_llm.py` and `finally/test/specs/chat.spec.ts`. |
| 5. Verified end-to-end | Backend gate `(cd finally/backend && uv run pytest -q)`, frontend build gate `(cd finally/frontend && npm run build)` in every frontend-delivering phase, and Chromium gate `(cd finally/test && npx playwright test --project=chromium)` with zero failures and zero skips. |

Phase ordering in `## Delivery phases` follows the SPEC dependency graph, so each acceptance criterion is first buildable at the phase that introduces its files and is fully verified by `testing-release`.
