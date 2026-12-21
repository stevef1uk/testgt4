# Architecture for fin

## Overview

FinAlly is a single-container, single-port AI trading workstation. A FastAPI backend (Python 3.12, managed with `uv`) serves both the REST/SSE API and the statically exported Next.js (TypeScript) frontend, on port 8010, with a volume-mounted SQLite database at `finally/db/finally.db`. Market data is provided by a provider-agnostic abstraction: a built-in Geometric Brownian Motion simulator by default, or a Massive (Polygon.io) REST poller when `MASSIVE_API_KEY` is set. Live prices are pushed to browsers via Server-Sent Events at `GET /api/stream/prices`.

Design goals are taken verbatim from SPEC: dark Bloomberg-terminal aesthetic, live price flash animations, sparkline accumulation, treemap portfolio heatmap, P&L chart, market-order trading (instant fill, no fees, no confirmation), an AI chat assistant that receives live price context and auto-executes trades, and a fully integrated single-page dashboard composed of all components (no stubs, no placeholder pages).

Key constraints:

- **Single origin**: Next.js is built with `output: "export"` to `finally/frontend/out/`, copied into the Python image, and served by FastAPI. `GET /` must return the real exported dashboard HTML, never a placeholder; if the export is missing the route returns an error (503) with a diagnostic body.
- **Lazy SQLite initialization**: the database is created and seeded on first use; no migrations, no manual setup.
- **Environment-driven providers**: `MASSIVE_API_KEY` selects real market data, `LLM_MOCK=true` selects deterministic mock LLM responses, and caller-exported env vars always take precedence over `.env` placeholders.
- **SSE event dispatch compatibility**: the stream emits both named events (`event: price`) and unnamed `data:` lines; the frontend listens with both `addEventListener("price")` and `onmessage`.
- **No routes outside SPEC Section 8**: `/api/stream/prices`, `/api/portfolio`, `/api/portfolio/trade`, `/api/portfolio/history`, `/api/watchlist`, `/api/watchlist/{ticker}`, `/api/chat`, `/api/health`.

## Planned file layout

All paths are relative to the layout root `finally/` and every path below is a concrete file (no directory placeholders).

Backend (Python / `uv`):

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

Frontend (Next.js static export / TypeScript):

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

E2E / Playwright test harness:

- `finally/test/package.json`
- `finally/test/playwright.config.ts`
- `finally/test/docker-compose.test.yml`
- `finally/test/e2e.spec.ts`
- `finally/test/pages/dashboard.page.ts`
- `finally/test/pages/watchlist.page.ts`
- `finally/test/pages/trade.page.ts`
- `finally/test/pages/portfolio.page.ts`
- `finally/test/pages/chat.page.ts`
- `finally/test/fixtures/base.ts`
- `finally/test/api/helpers.ts`
- `finally/test/specs/dashboard.spec.ts`
- `finally/test/specs/watchlist.spec.ts`
- `finally/test/specs/trading.spec.ts`
- `finally/test/specs/portfolio.spec.ts`
- `finally/test/specs/chat.spec.ts`
- `finally/test/specs/sse.spec.ts`
- `finally/test/specs/navigation.spec.ts`
- `finally/test/specs/mvp.spec.ts`

Repository support, deployment and docs:

- `finally/Dockerfile`
- `finally/docker-compose.yml`
- `finally/.env.example`
- `finally/.env`
- `finally/.gitignore`
- `finally/db/.gitkeep`
- `finally/scripts/start_mac.sh`
- `finally/scripts/stop_mac.sh`
- `finally/scripts/start_windows.ps1`
- `finally/scripts/stop_windows.ps1`
- `finally/planning/PLAN.md`

Runtime outputs that are deliberately not handwritten sources: `finally/frontend/out/` (Next.js export produced by `npm run build`), `finally/frontend/package-lock.json` (produced by `npm install --ignore-scripts`), and `finally/db/finally.db` (SQLite database created by the backend). Empty marker files with no behavior (`finally/db/.gitkeep`, and empty package initializers such as `finally/backend/app/api/__init__.py` when no code is required) are intentional.

## Module / bead ownership

| File | Owns (exported) | Must not define |
|---|---|---|
| `finally/backend/app/main.py` | `create_app(...) -> FastAPI`; `app`; `GET /` static serving; lifespan wiring (DB init, market provider start, snapshot task); static mount for `_next/static` assets | Route handlers for portfolio/watchlist/chat, market math, SQL |
| `finally/backend/app/api/__init__.py` | `create_api_router(...) -> APIRouter` (registers all canonical routers); `register_routes(app, deps)` helper | Business logic, DB SQL, market math |
| `finally/backend/app/api/schemas.py` | Pydantic models: `TradeRequest(ticker: str, quantity: float, side: Literal["buy","sell"])`, `TradeResponse`, `PositionOut`, `PortfolioResponse`, `PortfolioHistoryPoint`, `WatchlistItem`, `WatchlistAddRequest(ticker: str)`, `ChatRequest(message: str)`, `ChatResponse`, `HealthResponse` | Route handlers, persistence |
| `finally/backend/app/api/routes_portfolio.py` | `router` with `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` | Market data generation, LLM calls |
| `finally/backend/app/api/routes_watchlist.py` | `router` with `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}` | Portfolio math |
| `finally/backend/app/api/routes_chat.py` | `router` with `POST /api/chat` | Prompt construction, LLM transport, parsing |
| `finally/backend/app/db/connection.py` | `get_connection(path) -> sqlite3.Connection`; `init_db(path) -> None` (idempotent schema+seed) | Schema DDL text, seed rows, business logic |
| `finally/backend/app/db/schema.sql` | DDL for `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages` | Data access, seeding |
| `finally/backend/app/db/seed.py` | `seed_defaults(conn) -> None` (user `default`, cash `10000.0`, ten watchlist tickers) | Query helpers |
| `finally/backend/app/market/base.py` | `MarketDataProvider` ABC: `get_price(ticker) -> PriceQuote`, `get_prices(tickers) -> dict[str, PriceQuote]`, `start()`, `stop()` | Concrete provider logic |
| `finally/backend/app/market/simulator.py` | `SimulatorProvider(MarketDataProvider)` — GBM with per-ticker drift/volatility, correlated moves, random 2–5% events, ~500ms ticks, seeded realistic prices | Cache ownership, SSE emission |
| `finally/backend/app/market/massive_client.py` | `MassiveProvider(MarketDataProvider)` — REST polling for union of watched tickers, configurable interval (15s free tier) | GBM math |
| `finally/backend/app/market/cache.py` | `PriceCache` — latest price, previous price, timestamp, direction (`up`/`down`/`flat`), change and change percent per ticker | Provider selection |
| `finally/backend/app/market/stream.py` | `sse_price_stream(cache) -> AsyncIterator[str]` producing named (`event: price`) and unnamed `data:` frames | Business rules |
| `finally/backend/app/market/poller.py` | `start_market_task(app_state)` selecting provider from env, writing into `PriceCache`, exposing fast shutdown | Route handlers |
| `finally/backend/app/portfolio/repository.py` | CRUD: `get_profile`, `list_positions`, `upsert_position`, `delete_position`, `insert_trade`, `list_trades`, `insert_snapshot`, `list_snapshots`, watchlist add/list/remove, chat message insert/list | Valuation math, HTTP error shapes |
| `finally/backend/app/portfolio/engine.py` | `execute_trade(conn, cache, ticker, quantity, side) -> TradeResult`; validation (sufficient cash for buys, sufficient shares for sells), avg-cost update, cash update, snapshot trigger | HTTP responses, SQL DDL |
| `finally/backend/app/portfolio/snapshots.py` | `record_snapshot(conn, cache) -> None`; `portfolio_total_value(conn, cache) -> float`; periodic 30s task entry point | Trade execution |
| `finally/backend/app/llm/client.py` | `complete_chat(messages) -> str` — LiteLLM via OpenRouter to `openrouter/openai/gpt-oss-120b` (Cerebras provider), direct HTTP POST fallback on failure/timeout, mock mode when `LLM_MOCK=true` | Prompt text, response parsing |
| `finally/backend/app/llm/prompts.py` | `build_system_prompt() -> str`; `build_market_context(conn, cache) -> str` (cash, positions, watchlist paired with live prices, total value); `build_messages(...)` | LLM transport |
| `finally/backend/app/llm/parser.py` | `parse_llm_response(raw: str) -> ParsedChat` — multi-key resilience (`reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`), trade extraction from `trade` and `action` shapes, human-readable confirmation formatting | Execution, persistence |
| `finally/backend/app/llm/chat_service.py` | `handle_chat(conn, cache, message) -> ChatResponse` — load context, call client, parse, auto-execute trades/watchlist changes, persist `chat_messages` | HTTP routing |

| File | Owns (exported components) | Must not define |
|---|---|---|
| `finally/frontend/app/page.tsx` | The single-page dashboard composing `Header`, `Sidebar`, `MarketOverview`, `Watchlist`, `PriceChart`, `PortfolioSummary`, `PositionsTable`, `TradingPanel`, `PortfolioHeatmap`, `PnlChart`, `ChatAssistant`; shared state (selected ticker, portfolio refresh, watchlist refresh) | Low-level chart primitives |
| `finally/frontend/components/Header.tsx` | Title "FinAlly", `data-testid="connection-status"`, live `data-testid="cash-balance"` and portfolio total | API fetching beyond props |
| `finally/frontend/components/Watchlist.tsx` | Watchlist container `aria-label="Watchlist"`, ticker rows with price, change %, sparkline (SVG/canvas), price flash class, add/remove controls | Chart of selected ticker |
| `finally/frontend/components/MarketOverview.tsx` | `aria-label="Market overview"` summary of streamed prices | Structural page layout |
| `finally/frontend/components/PriceChart.tsx` | Selected-ticker chart with `aria-label` matching `/price chart/i` | Portfolio math |
| `finally/frontend/components/PortfolioSummary.tsx` | `data-testid="portfolio-summary"` equity, cash, unrealized P&L | Trade execution |
| `finally/frontend/components/PositionsTable.tsx` | `data-testid="positions-table"` rows: ticker, quantity, avg cost, current price, unrealized P&L, % change | API transport |
| `finally/frontend/components/PortfolioHeatmap.tsx` | `data-testid="portfolio-heatmap"` treemap sized by weight, colored by P&L | Snapshot persistence |
| `finally/frontend/components/PnlChart.tsx` | `data-testid="pnl-chart"` portfolio value over time from `/api/portfolio/history` | Heatmap layout math |
| `finally/frontend/components/TradingPanel.tsx` | `data-testid="trading-panel"` ticker input, quantity input, quick-select quantity buttons, Buy/Sell buttons, inline confirmation/error, ticker auto-fill from selection | Portfolio aggregation |
| `finally/frontend/components/ChatAssistant.tsx` | Docked chat card (`aria-label="AI assistant"` and `aria-label="Chat assistant"`), welcome message, bubbles, thinking indicator, input `aria-label="Message"`, Send button, inline `✓ Trade Fill: SIDE QTY TICKER` badges, JSON sanitization/unwrapping | Trade validation |
| `finally/frontend/components/Sidebar.tsx` | Navigation/panel shell | Data fetching |
| `finally/frontend/app/layout.tsx` | Root HTML shell, dark theme metadata, stylesheet imports | Dashboard state |
| `finally/frontend/app/globals.css` | Tailwind directives and dark palette (`#0d1117`, `#1a1a2e`, accents `#ecad0a`, `#209dd7`, `#753991`) | Component-local rules |
| `finally/frontend/app/polish.css` | Animations, price flash transitions, loading/empty states, responsive polish | Business logic |

## HTTP + entrypoint integration

### Canonical route table (verbatim from SPEC Section 8)

Market Data
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stream/prices` | SSE stream of live price updates |

Portfolio
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/portfolio` | Current positions, cash balance, total value, unrealized P&L |
| POST | `/api/portfolio/trade` | Execute a trade: `{ticker, quantity, side}` |
| GET | `/api/portfolio/history` | Portfolio value snapshots over time (for P&L chart) |

Watchlist
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/watchlist` | Current watchlist tickers with latest prices |
| POST | `/api/watchlist` | Add a ticker: `{ticker}` |
| DELETE | `/api/watchlist/{ticker}` | Remove a ticker |

Chat
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/chat` | Send a message, receive complete JSON response (message + executed actions) |

System
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check (for Docker/deployment) |

No aliases, no renamed paths, and no extra convenience routes are permitted.

### Entrypoint wiring (`finally/backend/app/main.py`)

`finally/backend/app/main.py` defines `def create_app(...) -> FastAPI` which wires the canonical routes, SSE, and the static fallback. Wiring order:

1. Parse configuration from environment (`.env` read from the project root; caller-exported environment variables take precedence over placeholder defaults). Resolve the SQLite path to `finally/db/finally.db` (overridable for tests).
2. Create the FastAPI app with a lifespan handler.
3. On lifespan startup: open the SQLite connection via `finally/backend/app/db/connection.py::get_connection` and call `init_db` (which applies `finally/backend/app/db/schema.sql` and calls `finally/backend/app/db/seed.py::seed_defaults`); construct `PriceCache`; start the market task from `finally/backend/app/market/poller.py` (simulator when `MASSIVE_API_KEY` is empty, Massive REST poller otherwise, using the shared `MarketDataProvider` interface in `finally/backend/app/market/base.py`); start the 30-second snapshot task from `finally/backend/app/portfolio/snapshots.py`.
4. Build the API router via `finally/backend/app/api/__init__.py::create_api_router(deps)` and include it on the app. Routers are the ones exported by `finally/backend/app/api/routes_portfolio.py`, `finally/backend/app/api/routes_watchlist.py`, `finally/backend/app/api/routes_chat.py`, plus the SSE route from `finally/backend/app/market/stream.py` and the health route.
5. Static serving: `frontend_root = Path(__file__).resolve().parents[2] / "frontend"`; the `GET /` route reads `frontend_root / "out" / "index.html"` and returns it. If the export file is missing the route returns HTTP 503 with a diagnostic body — never a hardcoded placeholder HTML page. `_next/static` assets are mounted from `frontend_root / "out"` so browser builds emit no 404s.
6. On lifespan shutdown: stop the market task and the snapshot task and close the connection.
7. Start the server on port 8010.

Runtime launch command (verbatim from SPEC):

```
uvicorn app.main:app --host 0.0.0.0 --port 8010
```

Local development equivalent, run from the backend project directory: `cd finally/backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010`. The Playwright `webServer` configuration uses `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010` with health URL `http://127.0.0.1:8010/api/health`.

### Request flow contracts

- `GET /api/portfolio` → `PortfolioResponse`: `cash_balance`, `total_value`, `unrealized_pnl`, `positions[]` each with `ticker`, `quantity`, `avg_cost`, `current_price`, `unrealized_pnl`, `change_percent`. Current prices come from `PriceCache`.
- `POST /api/portfolio/trade` → validates via `finally/backend/app/portfolio/engine.py::execute_trade`; insufficient cash or selling more than owned returns a 4xx error with a message and leaves cash/positions unchanged; success returns the trade fill plus updated portfolio figures and records a `portfolio_snapshots` row.
- `GET /api/portfolio/history` → list of `{total_value, recorded_at}` points ordered by time.
- `GET /api/watchlist` → list of `{ticker, price, previous_price, change, change_percent, direction}`; `POST /api/watchlist` adds (`{ticker}`) rejecting duplicates; `DELETE /api/watchlist/{ticker}` removes.
- `GET /api/stream/prices` → SSE frames carrying `ticker`, `price`, `previous_price`, `change`, `change_percent`, `timestamp`, `direction` (`up`, `down`, `flat`). Each tick is emitted both as `event: price` + `data: {...}` and as an unnamed `data: {...}` line, and the frontend registers both `addEventListener("price")` and `onmessage`.
- `POST /api/chat` → `finally/backend/app/llm/chat_service.py::handle_chat` loads live-price portfolio context, calls the LLM (or mock), parses via `finally/backend/app/llm/parser.py`, auto-executes any trade or watchlist change, persists the exchange in `chat_messages`, and returns `{reply, actions[]}`.
- `GET /api/health` → `{"status": "ok"}`; used by Docker and the E2E compose healthcheck (`curl -f http://localhost:8010/api/health`).

## Delivery phases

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
    qa_verify_command: 'test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && test -f finally/frontend/out/index.html'
    depends_on: []
    file_dependencies:
      finally/backend/app/main.py: [finally/backend/pyproject.toml, finally/backend/app/api/__init__.py]
      finally/backend/tests/test_health.py: [finally/backend/app/main.py]
      finally/frontend/app/layout.tsx: [finally/frontend/package.json, finally/frontend/tsconfig.json, finally/frontend/next.config.js, finally/frontend/app/globals.css]
      finally/frontend/app/page.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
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
    qa_verify_command: 'test -f finally/backend/app/db/schema.sql && test -f finally/backend/app/db/seed.py && test -f finally/backend/tests/test_schema.py && test -f finally/frontend/next-env.d.ts && test -f finally/Dockerfile && test -f finally/docker-compose.yml && test -f finally/.env.example && test -f finally/scripts/start_mac.sh && test -f finally/scripts/stop_mac.sh && test -f finally/db/.gitkeep && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build) && test -f finally/frontend/out/index.html && (cd finally/backend && uv run pytest tests/test_schema.py -q)'
    depends_on: [project-foundation]
    file_dependencies:
      finally/backend/app/db/seed.py: [finally/backend/app/db/schema.sql]
      finally/backend/tests/test_schema.py: [finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py]
      finally/frontend/next-env.d.ts: [finally/frontend/tsconfig.json, finally/frontend/next.config.js]
      finally/Dockerfile: [finally/frontend/package.json, finally/frontend/next.config.js, finally/backend/pyproject.toml, finally/backend/app/main.py]
      finally/docker-compose.yml: [finally/Dockerfile, finally/.env.example]
      finally/scripts/start_mac.sh: [finally/Dockerfile, finally/.env.example, finally/db/.gitkeep]
      finally/scripts/stop_mac.sh: [finally/Dockerfile]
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
      - finally/backend/tests/test_market.py
      - finally/backend/uv.lock
    qa_verify_command: 'test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)'
    depends_on: [project-foundation-support]
    file_dependencies:
      finally/backend/app/market/simulator.py: [finally/backend/app/market/base.py, finally/backend/app/market/cache.py]
      finally/backend/app/market/massive_client.py: [finally/backend/app/market/base.py, finally/backend/app/market/cache.py]
      finally/backend/app/market/poller.py: [finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/cache.py]
      finally/backend/app/market/stream.py: [finally/backend/app/market/cache.py]
      finally/backend/tests/test_market.py: [finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/cache.py, finally/backend/app/market/stream.py]
      finally/backend/uv.lock: [finally/backend/pyproject.toml]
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
    file_dependencies:
      finally/backend/app/db/connection.py: [finally/backend/app/db/schema.sql, finally/backend/app/db/seed.py]
      finally/backend/app/portfolio/repository.py: [finally/backend/app/db/connection.py]
      finally/backend/app/portfolio/engine.py: [finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py]
      finally/backend/app/portfolio/snapshots.py: [finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py]
      finally/backend/app/api/routes_portfolio.py: [finally/backend/app/api/schemas.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/snapshots.py, finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py]
      finally/backend/tests/test_portfolio.py: [finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/repository.py, finally/backend/app/portfolio/snapshots.py]
      finally/backend/tests/test_portfolio_api.py: [finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/schemas.py]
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
    file_dependencies:
      finally/backend/app/api/routes_watchlist.py: [finally/backend/app/api/schemas.py, finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py]
      finally/backend/tests/test_watchlist_api.py: [finally/backend/app/api/routes_watchlist.py]
      finally/frontend/components/Header.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
      finally/frontend/components/Watchlist.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
      finally/frontend/components/MarketOverview.tsx: [finally/frontend/components/Watchlist.tsx]
      finally/frontend/components/PriceChart.tsx: [finally/frontend/app/layout.tsx]
      finally/frontend/components/Sidebar.tsx: [finally/frontend/app/layout.tsx]
      finally/test/package.json: [finally/frontend/package.json]
      finally/test/pages/watchlist.page.ts: [finally/test/package.json]
      finally/test/specs/watchlist.spec.ts: [finally/test/pages/watchlist.page.ts]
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
    file_dependencies:
      finally/frontend/components/PortfolioSummary.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
      finally/frontend/components/TradingPanel.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
      finally/frontend/components/PositionsTable.tsx: [finally/frontend/app/layout.tsx]
      finally/frontend/components/PnlChart.tsx: [finally/frontend/app/layout.tsx]
      finally/frontend/components/PortfolioHeatmap.tsx: [finally/frontend/app/layout.tsx]
      finally/backend/tests/test_trading_flow.py: [finally/backend/app/api/routes_portfolio.py, finally/backend/app/portfolio/engine.py]
      finally/test/pages/trade.page.ts: [finally/test/package.json]
      finally/test/pages/portfolio.page.ts: [finally/test/package.json]
      finally/test/specs/trading.spec.ts: [finally/test/pages/trade.page.ts]
      finally/test/specs/portfolio.spec.ts: [finally/test/pages/portfolio.page.ts]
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
    file_dependencies:
      finally/backend/app/llm/client.py: [finally/backend/pyproject.toml]
      finally/backend/app/llm/prompts.py: [finally/backend/app/portfolio/repository.py, finally/backend/app/market/cache.py]
      finally/backend/app/llm/parser.py: [finally/backend/app/api/schemas.py]
      finally/backend/app/llm/chat_service.py: [finally/backend/app/llm/client.py, finally/backend/app/llm/prompts.py, finally/backend/app/llm/parser.py, finally/backend/app/portfolio/engine.py, finally/backend/app/portfolio/repository.py]
      finally/backend/app/api/routes_chat.py: [finally/backend/app/llm/chat_service.py, finally/backend/app/api/schemas.py]
      finally/backend/tests/test_llm.py: [finally/backend/app/llm/parser.py, finally/backend/app/llm/chat_service.py, finally/backend/app/llm/client.py]
      finally/frontend/components/ChatAssistant.tsx: [finally/frontend/app/layout.tsx, finally/frontend/app/globals.css]
      finally/frontend/components/ChatAssistant.test.tsx: [finally/frontend/components/ChatAssistant.tsx, finally/frontend/package.json]
      finally/test/pages/chat.page.ts: [finally/test/package.json]
  - id: application-polish
    title: Application Polish
    spec_focus: Application Polish
    required_files:
      - finally/frontend/app/polish.css
      - finally/.gitignore
      - finally/frontend/package-lock.json
      - finally/frontend/app/page.tsx
      - finally/scripts/start_windows.ps1
      - finally/scripts/stop_windows.ps1
      - finally/test/specs/chat.spec.ts
      - finally/test/specs/sse.spec.ts
      - finally/test/specs/navigation.spec.ts
      - finally/test/specs/mvp.spec.ts
    qa_verify_command: 'test -f finally/frontend/app/polish.css && test -f finally/.gitignore && test -f finally/frontend/app/page.tsx && test -f finally/scripts/start_windows.ps1 && test -f finally/scripts/stop_windows.ps1 && test -f finally/test/specs/chat.spec.ts && test -f finally/test/specs/sse.spec.ts && test -f finally/test/specs/navigation.spec.ts && test -f finally/test/specs/mvp.spec.ts && test -f finally/frontend/package-lock.json && (for c in Header Watchlist MarketOverview PriceChart PortfolioSummary PositionsTable TradingPanel ChatAssistant; do grep -q "<$c" finally/frontend/app/page.tsx || exit 1; done) && (cd finally/frontend && npm run build)'
    depends_on: [ai-trading-assistant]
    file_dependencies:
      finally/frontend/app/polish.css: [finally/frontend/app/globals.css]
      finally/frontend/app/page.tsx: [finally/frontend/components/Header.tsx, finally/frontend/components/Sidebar.tsx, finally/frontend/components/MarketOverview.tsx, finally/frontend/components/Watchlist.tsx, finally/frontend/components/PriceChart.tsx, finally/frontend/components/PortfolioSummary.tsx, finally/frontend/components/TradingPanel.tsx, finally/frontend/components/PositionsTable.tsx, finally/frontend/components/PnlChart.tsx, finally/frontend/components/PortfolioHeatmap.tsx, finally/frontend/components/ChatAssistant.tsx, finally/frontend/app/polish.css]
      finally/scripts/start_windows.ps1: [finally/Dockerfile, finally/.env.example]
      finally/frontend/package-lock.json: [finally/frontend/package.json]
      finally/scripts/stop_windows.ps1: [finally/Dockerfile]
      finally/test/specs/chat.spec.ts: [finally/test/pages/chat.page.ts]
      finally/test/specs/sse.spec.ts: [finally/test/pages/watchlist.page.ts]
      finally/test/specs/navigation.spec.ts: [finally/test/pages/watchlist.page.ts]
      finally/test/specs/mvp.spec.ts: [finally/test/pages/watchlist.page.ts, finally/test/pages/trade.page.ts, finally/test/pages/portfolio.page.ts, finally/test/pages/chat.page.ts]
  - id: testing-release
    title: Testing & Release
    spec_focus: Testing & Release
    required_files:
      - finally/.env
      - finally/planning/PLAN.md
      - finally/test/playwright.config.ts
      - finally/test/docker-compose.test.yml
      - finally/test/pages/dashboard.page.ts
      - finally/test/fixtures/base.ts
      - finally/test/api/helpers.ts
      - finally/backend/tests/test_api.py
      - finally/test/e2e.spec.ts
      - finally/test/specs/dashboard.spec.ts
    qa_verify_command: 'test -f finally/planning/PLAN.md && test -f finally/test/playwright.config.ts && test -f finally/test/docker-compose.test.yml && test -f finally/test/pages/dashboard.page.ts && test -f finally/test/fixtures/base.ts && test -f finally/test/api/helpers.ts && test -f finally/backend/tests/test_api.py && test -f finally/test/e2e.spec.ts && test -f finally/test/specs/dashboard.spec.ts && test -f finally/Dockerfile && test -f finally/.env && (cd finally/backend && uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)'
    depends_on: [application-polish]
    file_dependencies:
      finally/test/playwright.config.ts: [finally/test/package.json, finally/backend/app/main.py]
      finally/test/docker-compose.test.yml: [finally/Dockerfile, finally/.env.example, finally/test/playwright.config.ts]
      finally/.env: [finally/.env.example]
      finally/test/fixtures/base.ts: [finally/test/playwright.config.ts, finally/test/api/helpers.ts]
      finally/test/api/helpers.ts: [finally/test/package.json]
      finally/test/pages/dashboard.page.ts: [finally/test/fixtures/base.ts]
      finally/backend/tests/test_api.py: [finally/backend/app/main.py, finally/backend/app/api/routes_portfolio.py, finally/backend/app/api/routes_watchlist.py, finally/backend/app/api/routes_chat.py]
      finally/test/e2e.spec.ts: [finally/test/fixtures/base.ts, finally/test/pages/dashboard.page.ts]
      finally/test/specs/dashboard.spec.ts: [finally/test/pages/dashboard.page.ts]
      finally/planning/PLAN.md: [finally/backend/app/main.py, finally/test/playwright.config.ts]
```

Phases are declared in executable dependency order and the graph is acyclic. Every planned file is allocated to exactly one phase; `finally/frontend/app/page.tsx` and `finally/frontend/app/polish.css` are owned by `application-polish` (with the `project-foundation` version of the page being an incremental shell that later phases extend). `file_dependencies` lists concrete prerequisites delivered in the same or an earlier phase only.

## Requirements

### project-foundation

- Runnable application skeleton: `finally/backend/pyproject.toml` (uv project, FastAPI + uvicorn + pytest + httpx) and `finally/backend/app/main.py` exporting `create_app(...) -> FastAPI` plus `app`; `finally/backend/app/api/__init__.py` provides the API factory and route registration helper.
- `GET /api/health` returns 200 with a JSON body; verified by `finally/backend/tests/test_health.py`.
- Next.js static export project: `finally/frontend/package.json` (with a `build` script), `finally/frontend/tsconfig.json`, `finally/frontend/next.config.js` with `output: "export"` and default `distDir` so the export lands in `finally/frontend/out/`, `finally/frontend/app/layout.tsx`, `finally/frontend/app/page.tsx`, `finally/frontend/app/globals.css` (dark palette).
- `GET /` serves the real exported `finally/frontend/out/index.html` — the dashboard shell with the FinAlly heading; no placeholder/fallback HTML is permitted, and a missing export returns a diagnostic error status.
- Acceptance: manifests import, backend health test passes, `npm run build` produces `finally/frontend/out/index.html`.

### project-foundation-support

- `finally/backend/app/db/schema.sql` defines `users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages` exactly as SPEC Section 7, all with `user_id` defaulting to `"default"`.
- `finally/backend/app/db/seed.py` seeds one profile (`id="default"`, `cash_balance=10000.0`) and the ten default tickers (`AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`); idempotent.
- `finally/backend/tests/test_schema.py` verifies lazy initialization: creating a DB produces the tables and seed rows and re-running does not duplicate.
- `finally/frontend/next-env.d.ts` generated/committed, `finally/Dockerfile` (multi-stage Node→Python), `finally/docker-compose.yml`, `finally/.env.example` (`OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK`), `finally/scripts/start_mac.sh` and `finally/scripts/stop_mac.sh` (container start/stop preserving the named volume and caller env), `finally/db/.gitkeep`. The generated `finally/frontend/package-lock.json` is asserted here and owned by `application-polish`; `finally/.env` is owned by `testing-release`.
- Acceptance: frontend build still produces `finally/frontend/out/index.html` and the schema test passes.

### core-market-infrastructure

- `finally/backend/app/market/base.py` defines the `MarketDataProvider` interface; `finally/backend/app/market/simulator.py` implements GBM with correlated moves, occasional 2–5% events, ~500ms ticks, realistic seed prices; `finally/backend/app/market/massive_client.py` implements REST polling on a configurable interval (15s free tier) parsing into the same quote shape. Both are interchangeable behind the interface.
- `finally/backend/app/market/cache.py` holds latest price, previous price, timestamp, change, change percent and direction per ticker; `finally/backend/app/market/poller.py` selects the provider from `MASSIVE_API_KEY` and runs as an in-process background task writing to the cache.
- `finally/backend/app/market/stream.py` provides the `GET /api/stream/prices` SSE generator emitting both named `event: price` frames and unnamed `data:` frames.
- `finally/backend/uv.lock` is committed; `finally/backend/tests/test_market.py` asserts valid prices, GBM math sanity, Massive response parsing and interface conformance.
- Acceptance: market test suite passes; provider selection honours the environment variable.

### database-portfolio-engine

- `finally/backend/app/db/connection.py` opens SQLite and performs idempotent lazy schema+seed initialization; `finally/backend/app/portfolio/repository.py` provides the data-access layer.
- `finally/backend/app/portfolio/engine.py` executes market orders instantly with fractional shares: buys require sufficient cash, sells require sufficient shares (selling more than owned is rejected), `avg_cost` updates correctly, cash updates atomically, and trades are appended to `trades`.
- `finally/backend/app/portfolio/snapshots.py` records `portfolio_snapshots` immediately after each trade and every 30 seconds.
- `finally/backend/app/api/schemas.py` defines the Pydantic contracts; `finally/backend/app/api/routes_portfolio.py` implements `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history`.
- Acceptance: `tests/test_portfolio.py` (engine math and edge cases) and `tests/test_portfolio_api.py` (status codes, response shapes, state changes) pass.

### watchlist-market-ui

- `finally/backend/app/api/routes_watchlist.py` implements `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, rejecting duplicate adds and returning tickers with latest prices from the cache; covered by `finally/backend/tests/test_watchlist_api.py`.
- `finally/frontend/components/Header.tsx` (title "FinAlly", `data-testid="connection-status"`, `data-testid="cash-balance"`), `finally/frontend/components/Sidebar.tsx`, `finally/frontend/components/Watchlist.tsx` (`aria-label="Watchlist"`, live rows, price flash animation, sparkline accumulated from SSE, add/remove controls), `finally/frontend/components/MarketOverview.tsx` (`aria-label="Market overview"`), `finally/frontend/components/PriceChart.tsx` (selected-ticker chart with an `aria-label` matching `/price chart/i`).
- `finally/test/package.json`, `finally/test/pages/watchlist.page.ts`, `finally/test/specs/watchlist.spec.ts` describe the browser coverage for add/remove and live price updates.
- Acceptance: watchlist API test passes and the frontend production build succeeds with these components compiled.

### portfolio-visualisation-trading

- `finally/frontend/components/PortfolioSummary.tsx` (`data-testid="portfolio-summary"`), `finally/frontend/components/PositionsTable.tsx` (`data-testid="positions-table"`), `finally/frontend/components/PortfolioHeatmap.tsx` (`data-testid="portfolio-heatmap"` treemap sized by weight, colored by P&L), `finally/frontend/components/PnlChart.tsx` (`data-testid="pnl-chart"`), and `finally/frontend/components/TradingPanel.tsx` (`data-testid="trading-panel"` with ticker input, quantity input, quick-select buttons, Buy/Sell buttons, inline confirmation/error, ticker auto-fill on selection).
- `finally/backend/tests/test_trading_flow.py` covers end-to-end trading via the API: buy decreases cash and creates a position, sell increases cash and reduces/removes the position, insufficient cash and selling more than owned are rejected with unchanged state, and history records snapshots.
- `finally/test/pages/trade.page.ts`, `finally/test/pages/portfolio.page.ts`, `finally/test/specs/trading.spec.ts`, `finally/test/specs/portfolio.spec.ts` define the Page Objects and scenarios.
- Acceptance: trading flow backend tests pass and the frontend production build succeeds.

### ai-trading-assistant

- `finally/backend/app/llm/client.py` calls LiteLLM via OpenRouter (`openrouter/openai/gpt-oss-120b`, Cerebras provider) with structured output and falls back to a direct HTTP POST on failure or timeout; `LLM_MOCK=true` returns deterministic mock responses.
- `finally/backend/app/llm/prompts.py` builds the system prompt as "FinAlly, an AI trading assistant" and a market context that includes cash, positions with unrealized P&L, watchlist tickers paired with live prices from the price cache, and total portfolio value.
- `finally/backend/app/llm/parser.py` inspects multiple keys (`reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`), extracts a trade from `trade`/`action` shapes, and formats a human-readable confirmation instead of raw JSON.
- `finally/backend/app/llm/chat_service.py` orchestrates context loading, LLM call, parsing, auto-execution of trades and watchlist changes, persistence in `chat_messages`, and response assembly; `finally/backend/app/api/routes_chat.py` exposes `POST /api/chat`.
- `finally/frontend/components/ChatAssistant.tsx` implements the docked chat card (`aria-label="AI assistant"`, `aria-label="Chat assistant"`), welcome message, bubbles, thinking indicator, Enter/button submission, auto-scroll, inline `✓ Trade Fill: SIDE QTY TICKER` badges, portfolio refresh callbacks, and JSON sanitization; `finally/frontend/components/ChatAssistant.test.tsx` covers rendering and sanitization.
- `finally/backend/tests/test_llm.py` (run with `LLM_MOCK=true`) covers structured parsing of all schema variants, malformed responses, trade validation in chat, and auto-execution; `finally/test/pages/chat.page.ts` defines the chat Page Object.
- Acceptance: LLM tests pass in mock mode and the frontend production build succeeds.

### application-polish

- `finally/frontend/app/polish.css` adds animations, loading/empty states, responsive tweaks and accessibility refinements; `finally/frontend/app/page.tsx` is the fully integrated single page that mounts and renders `Header`, `Watchlist`, `MarketOverview`, `PriceChart`, `PortfolioSummary`, `PositionsTable`, `TradingPanel`, `PortfolioHeatmap`, `PnlChart` and `ChatAssistant` simultaneously inside dark card panels. Stubbing, mock-only JSX, or omitting any core component is prohibited.
- `finally/.gitignore` excludes generated artifacts (`finally/frontend/out/`, `finally/db/finally.db`, `node_modules`, `.next`, caches); `finally/scripts/start_windows.ps1` and `finally/scripts/stop_windows.ps1` are idempotent PowerShell equivalents.
- `finally/test/specs/chat.spec.ts`, `finally/test/specs/sse.spec.ts`, `finally/test/specs/navigation.spec.ts`, `finally/test/specs/mvp.spec.ts` specify chat, SSE reconnection, ticker-selection navigation and the full happy path.
- Acceptance: every core component name is referenced in `finally/frontend/app/page.tsx`, and the production build succeeds.

### testing-release

- `finally/planning/PLAN.md` documents the release and run procedure; `finally/test/playwright.config.ts` sets `baseURL` from `BASE_URL` or `http://localhost:8010`, 30s test / 60s assertion timeouts, 1 retry, a `chromium` project (`Desktop Chrome`), HTML+list reporters, and a `webServer` running `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010` with health URL `http://127.0.0.1:8010/api/health`.
- `finally/test/docker-compose.test.yml` builds from the repository root (`context: ..`), mounts the root at `/app`, sets `BASE_URL=http://app:8010` and `LLM_MOCK=true`, healthchecks `curl -f http://localhost:8010/api/health`, and runs `cd /app/test && npm install --ignore-scripts && npx playwright test --project=chromium`.
- `finally/test/pages/dashboard.page.ts`, `finally/test/fixtures/base.ts`, `finally/test/api/helpers.ts`, `finally/backend/tests/test_api.py`, `finally/test/e2e.spec.ts`, `finally/test/specs/dashboard.spec.ts` complete coverage of dashboard content, component composition, connection status, dark theme, and API contracts.
- Acceptance command executes real browser tests (no `--list`): backend pytest plus `npx playwright test --project=chromium`, all passing, with real content and interaction assertions (ticker text, `$10,000` cash, click/submit state changes), and no placeholder-string assertions.

## Unit tests

Backend (pytest, run from `finally/backend` with `uv run pytest`):

| Requirement area | Test file | Key assertions |
|---|---|---|
| Health & app factory | `finally/backend/tests/test_health.py` | `create_app()` builds; `GET /api/health` returns 200 JSON |
| Schema & seed | `finally/backend/tests/test_schema.py` | Tables created, seed profile `cash_balance=10000.0`, ten default tickers, re-init idempotent |
| Market data | `finally/backend/tests/test_market.py` | Simulator produces positive prices, GBM step math, Massive response parsing, both providers conform to `MarketDataProvider`, cache direction `up`/`down`/`flat` |
| Portfolio math | `finally/backend/tests/test_portfolio.py` | Buy/sell cash and position updates, avg-cost recomputation, unrealized P&L, sell-more-than-owned rejected, insufficient cash rejected, snapshot rows written |
| Portfolio API | `finally/backend/tests/test_portfolio_api.py` | `GET /api/portfolio`, `POST /api/portfolio/trade`, `GET /api/portfolio/history` status codes and response shapes |
| Watchlist API | `finally/backend/tests/test_watchlist_api.py` | List with live prices, add, duplicate rejected, delete |
| Trading flow | `finally/backend/tests/test_trading_flow.py` | Sequential trades update cash/positions, rejection paths leave state unchanged, history grows |
| LLM | `finally/backend/tests/test_llm.py` (with `LLM_MOCK=true`) | Multi-key parsing, trade extraction, malformed response handling, mock determinism, auto-execution validation errors surfaced |
| API surface | `finally/backend/tests/test_api.py` | All Section 8 routes registered with exact paths/methods; no extra routes |

Frontend (React Testing Library):

- `finally/frontend/components/ChatAssistant.test.tsx` — welcome message render, user/assistant bubbles, thinking indicator, JSON payload sanitization (no raw `{...}` in bubbles), trade fill badge rendering.

## Integration and testing

- Backend imports `app.main:create_app`, which composes DB connection, market poller, portfolio routes, watchlist routes, chat routes, SSE and static serving on one FastAPI app. The market cache is the single integration point between the market provider and every consumer (SSE, portfolio valuation, chat context).
- The same provider interface is swapped by `MASSIVE_API_KEY`; tests exercise both providers without touching downstream code.
- Full backend suite: `cd finally/backend && uv run pytest -q`.
- The Playwright `webServer` entry starts the backend for host runs; the Docker compose harness starts the container for CI. Tests run with `LLM_MOCK=true` for determinism.
- State isolation between test files uses container/volume recreation (`docker compose -f test/docker-compose.test.yml down -v && up -d`), consistent with the Section 8 route set — no reset endpoint is added.
- Browser-side assertions must assert real content (ticker names, `$10,000`, portfolio figures, chat text) and include at least one real interaction followed by a DOM/API state-change assertion.

## Docker & Deployment

`finally/Dockerfile` is a two-stage build:

**Stage 1 — Node build stage on the node:20-slim base image.** Copies `finally/frontend/package.json` and the rest of the frontend sources, runs the dependency install declared by that manifest, and runs the production build (`npm run build`) which, with `output: "export"` in `finally/frontend/next.config.js`, produces the static export at `finally/frontend/out/` containing `finally/frontend/out/index.html`.

Stage 1 base image directive, as declared verbatim in `finally/Dockerfile`:

```dockerfile
FROM node:20-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install --ignore-scripts
COPY frontend/ ./
RUN npm run build
```

**Stage 2 — Python runtime stage on the python:3.12-slim base image.** Installs `uv`, copies the backend sources (`finally/backend/`) and `finally/backend/uv.lock`, runs `uv sync` to install Python dependencies from the lockfile, and **consumes the Stage 1 artifact** with `COPY --from=frontend /frontend/out /app/frontend/out`. The stages are related, not independent: the final image has no Node toolchain and serves the export produced by Stage 1. Stage 2 also exposes port 8010 with `EXPOSE 8010` and starts the server with `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]`, matching the SPEC runtime command verbatim: `uvicorn app.main:app --host 0.0.0.0 --port 8010`.

Stage 2 base image directive, as declared verbatim in `finally/Dockerfile`:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --no-dev
COPY backend/ ./
COPY --from=frontend /frontend/out /app/frontend/out
EXPOSE 8010
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
```

The static serving contract in `finally/backend/app/main.py` agrees with the Dockerfile: `frontend_root = Path(__file__).resolve().parents[2] / "frontend"` and `GET /` reads `frontend_root / "out" / "index.html"`.

Persistence: `finally/db/` in the repository maps to `/app/db` in the container, so the SQLite file `finally/db/finally.db` persists via a named Docker volume. Reference run command: `docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally`.

`finally/docker-compose.yml` is an optional convenience wrapper. `finally/scripts/start_mac.sh` preserves caller-exported environment variables (so a real `OPENROUTER_API_KEY` is not overwritten by a `.env` placeholder), builds `finally/frontend/out/index.html` via `(cd frontend && npm run build)` if missing, builds the image if needed, and launches the container forwarding any caller overrides with `-e`; `finally/scripts/stop_mac.sh` stops and removes the container without deleting the volume. `finally/scripts/start_windows.ps1` and `finally/scripts/stop_windows.ps1` are the PowerShell equivalents. All scripts are idempotent.

### Dockerfile contract (explicit criteria)

1. **Base images used in `finally/Dockerfile`:**
   - Stage 1 (builder): `node:20-slim` — declared as `FROM node:20-slim AS frontend`.
   - Stage 2 (runtime): `python:3.12-slim` — declared as `FROM python:3.12-slim`.
2. **Multi-stage build steps (discrete stages, with `COPY --from`):**
   - Stage 1 (`frontend`) builds the Next.js static export: it copies `finally/frontend/package.json`, runs `npm install --ignore-scripts`, copies the remaining frontend sources, and runs `npm run build`, which emits `finally/frontend/out/` (including `finally/frontend/out/index.html`) because `finally/frontend/next.config.js` sets `output: "export"`.
   - Stage 2 (runtime, no Node toolchain) installs `uv`, copies `finally/backend/pyproject.toml` and `finally/backend/uv.lock`, runs `uv sync --no-dev`, copies the backend sources, and consumes the Stage 1 artifact with the explicit copy instruction `COPY --from=frontend /frontend/out /app/frontend/out`. The `--from=frontend` handoff makes Stage 2 depend on Stage 1; the stages are not independent builds.
3. **Exposed port:** `EXPOSE 8010` in Stage 2, so the single container publishes and serves on port 8010.
4. **CMD / entrypoint:** Stage 2 runs the server with the exact instruction `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]`, which is the SPEC runtime command `uvicorn app.main:app --host 0.0.0.0 --port 8010`.

Consolidated `finally/Dockerfile` directive sequence (the four criteria above appear verbatim in this list):

```dockerfile
FROM node:20-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install --ignore-scripts
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --no-dev
COPY backend/ ./
COPY --from=frontend /frontend/out /app/frontend/out
EXPOSE 8010
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]

## E2E / integration testing

- Playwright suite lives in `finally/test/`, configured by `finally/test/playwright.config.ts` (chromium project, `baseURL` from `BASE_URL`, 30s test timeout, 1 retry, HTML+list reporters, `webServer` executing `cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010` against `http://127.0.0.1:8010/api/health`).
- Docker harness: `finally/test/docker-compose.test.yml` builds from the project root (`context: ..`), mounts the root at `/app`, sets `BASE_URL=http://app:8010` and `LLM_MOCK=true`, healthchecks `curl -f http://localhost:8010/api/health`, and runs `cd /app/test && npm install && npx playwright test --project=chromium`.
- Page Objects: `finally/test/pages/dashboard.page.ts`, `finally/test/pages/watchlist.page.ts`, `finally/test/pages/trade.page.ts`, `finally/test/pages/portfolio.page.ts`, `finally/test/pages/chat.page.ts`; shared fixtures in `finally/test/fixtures/base.ts`; API helpers in `finally/test/api/helpers.ts`. Tests use `getByRole`/`getByText`/`getByTestId` only.
- Scenarios: `finally/test/specs/dashboard.spec.ts` (heading `FinAlly`, `$10,000`, ten tickers, connection status, dark theme, complete component composition), `finally/test/specs/watchlist.spec.ts` (add/remove, flash, sparkline, duplicate rejection), `finally/test/specs/trading.spec.ts` (buy/sell cash and position changes, insufficient cash, sell more than owned), `finally/test/specs/portfolio.spec.ts` (positions table, heatmap colors, P&L chart, empty portfolio), `finally/test/specs/chat.spec.ts` (send, non-empty reply without raw JSON, AI trade fill badge, watchlist change via chat, loading indicator), `finally/test/specs/sse.spec.ts` (connection, price updates, reconnection, multiple tickers), `finally/test/specs/navigation.spec.ts` (ticker click selects chart, switching, active highlight), `finally/test/specs/mvp.spec.ts` (full journey), plus `finally/test/e2e.spec.ts`.
- Reset between files: `docker compose -f test/docker-compose.test.yml down -v && docker compose -f test/docker-compose.test.yml up -d` — no reset route outside Section 8.
- Release gate: `(cd finally/backend && uv run pytest -q) && (cd finally/test && npm install --ignore-scripts && npx playwright test --project=chromium)`. Enumeration-only (`--list`) is forbidden.

## Acceptance mapping

| SPEC goal | Design element |
|---|---|
| Single container, single port 8010 | FastAPI serves API, SSE and static export; Docker `EXPOSE 8010`; `uvicorn app.main:app --host 0.0.0.0 --port 8010` |
| First launch shows watchlist, $10,000, dark terminal, chat panel | Seed data (`finally/backend/app/db/seed.py`) plus `finally/frontend/app/page.tsx` composing all components |
| Live streaming prices with flash + sparklines | `finally/backend/app/market/simulator.py`/`massive_client.py` → `finally/backend/app/market/cache.py` → `finally/backend/app/market/stream.py` SSE ↔ `finally/frontend/components/Watchlist.tsx` |
| Click ticker → chart | `finally/frontend/components/Watchlist.tsx` selection state feeding `finally/frontend/components/PriceChart.tsx` and `finally/frontend/components/TradingPanel.tsx` |
| Buy/sell, instant fill, no fees | `finally/backend/app/portfolio/engine.py` + `finally/backend/app/api/routes_portfolio.py` + `finally/frontend/components/TradingPanel.tsx` |
| Heatmap + P&L chart + positions table | `finally/frontend/components/PortfolioHeatmap.tsx`, `PnlChart.tsx`, `PositionsTable.tsx` backed by `/api/portfolio` and `/api/portfolio/history` |
| AI chat with live-price context and auto-execution | `finally/backend/app/llm/prompts.py`, `chat_service.py`, `parser.py`, `finally/backend/app/api/routes_chat.py`, `finally/frontend/components/ChatAssistant.tsx` |
| Watchlist management (manual + chat) | `finally/backend/app/api/routes_watchlist.py`, `finally/frontend/components/Watchlist.tsx`, chat action execution |
| Persistence across restarts | SQLite at `finally/db/finally.db` on the `finally-data` volume |
| Animated initial state + reset | Never placeholders: content assertions for ticker names, `$10,000`, chat text; interaction-and-state-change E2E requirement |
| Real LLM without new routes | Same Section 8 route set in every phase; no extra routes |
| Reproducible E2E | `finally/test/docker-compose.test.yml` + `finally/test/playwright.config.ts` with `LLM_MOCK=true` |
