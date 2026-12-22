# Test Plan — FinAlly

## Requirements → tests

### project-foundation
Requirement: FastAPI uv project with create_app in finally/backend/app/main.py; GET /api/health returns {"status": "ok"}; GET / serves the Next.js export index.html or returns 503 diagnostic when missing, never a placeholder.
Level: unit
Test file: finally/backend/tests/test_health.py
Bead ID: fin-rw1 (page.tsx skeleton, open; owns FinAlly heading and static-export build); fin-la1 (next.config.js output export, in_progress); fin-3h5 (layout.tsx, open). Backend test_health.py companion: no open bead in bd list (fin-lbx is closed; fin-ykj is not listed), so Planner must reopen or create the owning bead before implementation.
Phase: project-foundation
Scenarios:
- GET /api/health returns 200 and body {"status": "ok"}
- GET / with FRONTEND_OUT_DIR containing index.html returns 200 and exact file contents
- GET / with FRONTEND_OUT_DIR lacking index.html returns 503 with a diagnostic naming the missing index.html path, not an HTML placeholder
- main.py imports no app.db or app.market module
- next.config.js sets output to 'export' and npm run build writes finally/frontend/out/index.html
- skeleton page (page.tsx) renders the FinAlly heading in the built export HTML, with no later-phase component imports
Assertions:
- status codes 200 / 503 match exactly
- health body equals {"status": "ok"} after JSON decoding
- 503 body names index.html and is not an HTML placeholder page
- import of app.main succeeds via uv run python -c "import app.main"
- finally/frontend/out/index.html exists after npm run build (static export check, build gate, no browser)
- out/index.html contains the text FinAlly inside the heading element

### project-foundation-support
Requirement: SQLite schema in finally/backend/app/db/schema.sql with six tables and lazy seed (user default, cash 10000.0, ten watchlist tickers) in finally/backend/app/db/seed.py; the schema test reads SQL directly via sqlite3 without importing connection.py.
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: pending
Phase: project-foundation-support
Scenarios:
- schema.sql applied to an empty sqlite3 database creates the six tables
- seed inserts user default with cash 10000.0
- seed inserts exactly ten default watchlist tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX
- re-running seed does not duplicate rows
Assertions:
- sqlite_master lists six expected table names
- cash value equals 10000.0
- watchlist row count equals 10 and the ticker set matches the spec
- test module does not import app.db.connection

### core-market-infrastructure
Requirement: MarketDataProvider base; GBM simulator; Massive REST client; shared PriceCache; background poller; select_provider returns SimulatorProvider when MASSIVE_API_KEY is unset or empty and MassiveProvider when non-empty; lifespan creates app.state.price_cache and starts/stops the background market task; GET /api/stream/prices returns 200 text/event-stream with named event: price frames and unnamed data: frames whose JSON carries ticker, price, previous_price, change, change_percent, timestamp, direction.
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v (test_market.py companion bead per plan.md; source beads fin-oma (in_progress), fin-e0q, fin-aru, fin-8ez, fin-b08, fin-yxs, fin-wbt, and fin-7s7 (select_provider in market/__init__.py) implement the code under test)
Phase: core-market-infrastructure
Scenarios:
- GBM simulator produces positive prices that move over successive ticks
- Massive response parsing maps a fixture payload to price updates
- SimulatorProvider and MassiveProvider satisfy the MarketDataProvider interface
- PriceCache update, get and all return latest values; previous_price tracks the prior value
- poller run_market_task writes provider output into PriceCache on each tick
- poller survives a single failed provider fetch and updates the cache again on the next tick
- select_provider with MASSIVE_API_KEY unset or empty returns SimulatorProvider
- select_provider with a non-empty MASSIVE_API_KEY returns MassiveProvider without a network call
- lifespan: create_app sets app.state.price_cache, starts run_market_task on startup and stops the provider on shutdown
- GET /api/stream/prices via TestClient returns 200 with content type text/event-stream and at least one event: price frame plus an unnamed data: frame
Assertions:
- every simulated price is greater than 0
- parsed Massive fixture yields the expected ticker and price values
- isinstance checks against MarketDataProvider pass for both providers
- PriceCache.get returns the most recent update after repeated writes
- cache value for a ticker changes after one poller tick and remains present after a tick whose fetch raised
- select_provider returns the expected class for unset, empty and non-empty key
- app.state.price_cache is a PriceCache after startup; provider stop is called on shutdown
- stream response status is 200 and content type starts with text/event-stream
- each data: JSON decodes to an object with keys ticker, price, previous_price, change, change_percent, timestamp, direction

### database-portfolio-engine
Requirement: Repository CRUD for six tables (repository.py, fin-f91); market-order trade engine with zero fees, weighted average cost, no short selling, invalid trades return 4xx and leave state unchanged (engine.py, fin-8x5); snapshots every 30s and after each trade (snapshots.py, fin-t3i); routes GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history (routes_portfolio.py, fin-126; schemas fin-7ip; connection fin-1lq).
Level: unit
Test file: finally/backend/tests/test_portfolio.py
Bead ID: fin-chp (test file; source beads fin-8x5, fin-t3i, fin-f91, fin-1lq)
Phase: database-portfolio-engine
Scenarios:
- init_db on an empty path creates six tables and the default seed; calling it twice adds no duplicate rows
- repository CRUD round-trips positions, trades, snapshots, and watchlist rows
- buy with insufficient cash raises a rejection and leaves cash and positions unchanged
- sell above held quantity is rejected with no state change
- weighted average cost updates correctly across two buys at different prices
- selling the full position deletes the position row
- record_snapshot computes cash plus marked-to-market positions and writes one snapshot row per call
Assertions:
- cash after buy equals previous cash minus quantity times price with zero fees
- weighted average cost matches expected value after two buys
- each rejection path asserts unchanged cash and positions, not only the happy path
- snapshot total_value equals cash plus sum of quantity times price
- run with: cd finally/backend && uv run pytest tests/test_portfolio.py -q

### database-portfolio-engine
Requirement: HTTP routes GET /api/portfolio returns cash, positions with unrealized P&L and total value; POST /api/portfolio/trade returns 4xx for rejected trades with state unchanged; GET /api/portfolio/history returns snapshots ordered by time (routes_portfolio.py, fin-126).
Level: integration
Test file: finally/backend/tests/test_portfolio_api.py
Bead ID: fin-lv4 (test file; source beads fin-126, fin-7ip, fin-f91, fin-8x5, fin-t3i)
Phase: database-portfolio-engine
Scenarios:
- buy then sell updates cash, positions, and realized math per weighted average cost (unit math lives in test_portfolio.py)
- selling more than owned returns 4xx and state is unchanged
- buying with insufficient cash returns 4xx and state is unchanged
- POST /api/portfolio/trade records a snapshot; GET /api/portfolio/history returns snapshots
- GET /api/portfolio returns cash, positions, total value, unrealized P&L
Assertions:
- trade response status 200 on valid trades, 4xx on rejected trades
- cash after buy equals previous cash minus quantity times price with zero fees
- history list length increases after each trade
- rejected trade leaves cash and positions unchanged
- run with: cd finally/backend && uv run pytest tests/test_portfolio_api.py -q

### watchlist-market-ui
Requirement: Routes GET /api/watchlist, POST /api/watchlist {ticker}, DELETE /api/watchlist/{ticker}; duplicate adds create no duplicate rows; Header, Sidebar, MarketOverview, Watchlist, PriceChart frontend modules with watchlist page object and spec.
Level: integration
Test file: finally/backend/tests/test_watchlist_api.py
Bead ID: pending
Phase: watchlist-market-ui
Scenarios:
- GET /api/watchlist lists the ten seeded tickers with latest prices
- POST /api/watchlist adds a ticker and returns it in the list
- duplicate POST does not create a second row
- DELETE /api/watchlist/{ticker} removes the ticker
- watchlist.spec.ts adds and removes a ticker through the UI and checks API state via page.request
Assertions:
- add returns 200 or 201 and list length increases by exactly one
- duplicate add leaves list length unchanged
- delete returns success and ticker absent from subsequent GET
- UI spec clicks the add control, types a ticker, and asserts the new row and GET /api/watchlist content

### portfolio-visualisation-trading
Requirement: Frontend PortfolioSummary, TradingPanel, PositionsTable, PnlChart, PortfolioHeatmap with spec data-testid values; backend trading-flow tests; trade and portfolio page objects and specs.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: pending
Phase: portfolio-visualisation-trading
Scenarios:
- buy a position through the trade panel and verify cash, positions table, and heatmap change
- sell a position through the trade panel and verify cash and P&L change
- portfolio spec verifies summary, positions table, heatmap, and P&L chart render real values
- backend trading-flow tests in test_trading_flow.py cover full buy-sell cycle
Assertions:
- after clicking buy, the positions table shows the ticker with quantity
- after clicking sell, cash in the summary increases
- summary displays a currency value matching $ format, not a placeholder
- heatmap and P&L chart elements are present with non-empty content

### ai-trading-assistant
Requirement: POST /api/chat via chat_service with live prices and portfolio context; LiteLLM via OpenRouter with direct HTTP fallback; multi-key parser; auto-execution of trades and watchlist changes; ChatResponse with reply and actions; LLM_MOCK=true deterministic; ChatAssistant renders Trade Fill badge and inline role="alert" errors; raw JSON never renders.
Level: integration
Test file: finally/backend/tests/test_llm.py
Bead ID: pending
Phase: ai-trading-assistant
Scenarios:
- (A) "buy 1 AAPL" returns 200 with trade action ok true; GET /api/portfolio shows AAPL quantity 1 and reduced cash
- (B) "sell 1 AAPL" with no holdings returns ok false (no short selling); cash and positions unchanged
- (C) buy exceeding cash returns ok false with insufficient-cash detail; no state change
- (D) watchlist add PYPL persists; remove deletes it
- (E) chat_messages assistant row stores executed actions JSON
- (F) prompt passed to LLM client contains live price string e.g. AAPL ($190.50)
- (G) identical messages yield identical reply and actions; empty message returns 422
- multi-key parsing (reply, response, message, content, action, error, suggestion); stringified JSON unwrapped; injected completion handled
- ChatAssistant.test.tsx covers sanitization and loading state
Assertions:
- response JSON has keys reply and actions
- reply never contains raw {...} JSON text
- trade action fields ticker, side, quantity match request
- empty message yields HTTP 422

### application-polish
Requirement: Composed finally/frontend/app/page.tsx mounting all eleven UI modules; polish.css, postcss.config.mjs, .gitignore, Windows scripts; chat, SSE, navigation, MVP specs.
Level: ui
Test file: finally/test/specs/navigation.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- all eleven UI modules (Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, ChatAssistant) are mounted on the dashboard
- navigating the page produces no console errors and no asset 404s
- chat.spec.ts types "buy 1 AAPL", clicks Send, asserts Trade Fill badge and cash update
- sse.spec.ts asserts price cells change over time and reconnect after forced disconnect
Assertions:
- each module's data-testid is visible in the DOM
- console error count is zero and no response status 404 for assets
- Trade Fill badge text is visible after send
- price text changes between two samples

### testing-release
Requirement: Playwright config, Docker test harness, page objects, fixtures, API helpers, finally/backend/tests/test_api.py, E2E golden path, dashboard spec; full pytest and Chromium runs with zero failures and zero skips.
Level: ui
Test file: finally/test/e2e.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- golden path: load dashboard, buy a position, see it in positions table and heatmap, sell it, confirm P&L history snapshot advances
- dashboard.spec.ts checks FinAlly heading, $10,000 cash, connection indicator, and ten tickers
- test_api.py covers status codes, response shapes, and error handling with LLM_MOCK=true
Assertions:
- after buy click, positions table row for the ticker appears with quantity
- after sell click, P&L history point count increases
- dashboard shows the rendered string $10,000 and all ten ticker symbols
- pytest and Chromium suites report zero failures and zero skips
