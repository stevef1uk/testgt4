# Test Plan — FinAlly

## Requirements → tests

### project-foundation
Requirement: GET /api/health returns 200 with {"status": "ok"}; GET / serves the Next.js static export index.html or a 503 diagnostic, never a placeholder page.
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- /api/health via TestClient returns the exact health body
- GET / with an exported index.html present (FRONTEND_OUT_DIR set to a tmp dir) returns the exported HTML with status 200 and text/html content type
- GET / with the export missing returns 503 with a diagnostic body and no placeholder markup
- importing app.main loads no app.db or app.market module
Assertions:
- /api/health status 200 and decoded JSON equals {"status": "ok"}
- GET / status 503 when index.html is missing; body names the missing export
- GET / status 200 when index.html exists, content-type text/html, and body equals the exported index.html bytes
- sys.modules has no app.db or app.market entries after import app.main

### project-foundation-support
Requirement: schema.sql creates the six tables; seed.py lazily seeds user "default" with cash_balance 10000.0 and the ten default watchlist tickers without importing app.db.connection.
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- applying schema.sql to an in-memory sqlite3 database creates users_profile, watchlist, positions, trades, portfolio_snapshots, chat_messages
- seed run twice does not duplicate rows
- watchlist seed equals AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX
- duplicate (user_id, ticker) insert into watchlist is rejected
Assertions:
- sqlite_master table names include all six tables
- users_profile cash_balance equals 10000.0 for id "default"
- watchlist ticker set equals the ten default tickers
- sqlite3.IntegrityError raised on duplicate watchlist insert
- test source does not import app.db.connection

### core-market-infrastructure
Requirement: MarketDataProvider interface, GBM simulator, Massive REST parsing, shared PriceCache, env-driven select_provider, and GET /api/stream/prices emitting named event: price frames and unnamed data: frames.
Level: integration
Test file: finally/backend/tests/test_market.py
Bead ID: fin-82v
Phase: core-market-infrastructure
Scenarios:
- simulator GBM prices stay positive and move across steps
- Massive REST response parsed into the common quote format with no network call
- PriceCache update derives previous_price, change, change_percent and direction
- select_provider returns SimulatorProvider when MASSIVE_API_KEY is unset and MassiveProvider when set
- TestClient on GET /api/stream/prices receives at least one event: price frame and one unnamed data: frame
Assertions:
- each provider is an instance of MarketDataProvider
- SSE JSON carries ticker, price, previous_price, change, change_percent, timestamp, direction
- direction is one of up, down, flat
- no outbound HTTP call is made in the Massive selection test

### database-portfolio-engine
Requirement: repository CRUD; market-order trade engine with zero fees, weighted average cost, no short selling and 4xx rejection that leaves state unchanged; snapshots after each trade and every 30s; routes GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history.
Level: integration
Test file: finally/backend/tests/test_portfolio.py, finally/backend/tests/test_portfolio_api.py
Bead ID: fin-chp, fin-lv4
Phase: database-portfolio-engine
Scenarios:
- test_portfolio.py: repeated buys produce weighted avg_cost; partial sell keeps avg_cost; full sell removes the position row
- test_portfolio.py: insufficient cash and oversell are rejected; non-positive quantity is rejected
- test_portfolio.py: post-trade snapshot equals cash plus sum(quantity times price)
- test_portfolio_api.py: POST /api/portfolio/trade returns 200 for a valid fill and 4xx for a rejected one with unchanged state
- test_portfolio_api.py: GET /api/portfolio returns positions, cash, total value and unrealized P&L; GET /api/portfolio/history returns snapshots
- test_portfolio.py: repository CRUD round-trips all six tables (users_profile, watchlist, positions, trades, portfolio_snapshots, chat_messages); read methods do not mutate state; snapshots are returned ordered by recorded_at
- test_portfolio.py: get_connection returns sqlite3.Row rows and has PRAGMA foreign_keys enabled
- test_portfolio.py: init_db is idempotent; a second call keeps one default user with cash 10000.0 and exactly ten watchlist tickers
- test_portfolio.py: portfolio valuation skips a position with no cached price and still counts the other positions
- test_portfolio_api.py: POST /api/portfolio/trade with a missing ticker, invalid side, or non-positive quantity returns 4xx and leaves positions and cash unchanged
- test_portfolio_api.py: GET /api/portfolio/history returns snapshots in ascending recorded_at order after several trades
- test_portfolio_api.py: app lifespan startup runs init_db and schedules the 30-second record_snapshot loop; shutdown cancels that task
Assertions:
- avg_cost equals the weighted average of fills
- cash_balance equals 10000 minus quantity times fill price for a buy
- rejected trade status is 4xx and positions and cash are unchanged
- history list is non-empty and each entry has total_value and recorded_at
- rejected trades for missing ticker, invalid side, or non-positive quantity return 4xx; positions and cash are identical before and after
- history entries are ordered ascending by recorded_at
- get_connection yields sqlite3.Row rows and PRAGMA foreign_keys returns 1
- init_db second call leaves users_profile count at 1 and watchlist count at 10
- valuation excludes the market value of a position without a cached price
- lifespan startup invokes init_db and starts the 30-second snapshot task; shutdown cancels it

### watchlist-market-ui
Requirement: watchlist routes GET, POST and DELETE /api/watchlist/{ticker} with duplicate adds not creating duplicate rows; Header, Sidebar, MarketOverview, Watchlist and PriceChart render live prices, support add and remove, and select a ticker.
Level: ui
Test file: finally/test/specs/watchlist.spec.ts
Bead ID: fin-82q
Phase: watchlist-market-ui
Scenarios:
- type PYPL and click add; PYPL row appears
- remove AAPL; nine rows remain
- re-add AAPL; exactly one AAPL row
- clicking a ticker updates the price chart label
- backend: test_watchlist_api.py covers list, add, duplicate and remove
Assertions:
- GET /api/watchlist via page.request includes PYPL after add and excludes AAPL after remove
- watchlist row count is 9 after removal
- price text matches $[\d,.]+
- chart label shows the clicked ticker symbol

### portfolio-visualisation-trading
Requirement: PortfolioSummary, TradingPanel, PositionsTable, PnlChart and PortfolioHeatmap render real values; buy and sell through the trading panel update cash, positions and P&L; insufficient cash and overselling show errors.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: fin-vh4
Phase: portfolio-visualisation-trading
Scenarios:
- buy 10 AAPL through the trade panel; cash drops by 10 times price and the positions table shows qty 10
- sell 5 AAPL; quantity falls to 5 and cash rises
- buy 999999 shows an error and cash is unchanged
- sell 999999 shows an error and position is unchanged
- heatmap contains SVG rectangles; P&L chart renders data
- backend: test_trading_flow.py covers buy and sell math, P&L and snapshots
Assertions:
- cash-balance text matches the expected numeric value after each trade
- positions-table row for AAPL shows quantity 10, then 5
- role="alert" error text is visible for rejected orders
- /api/portfolio/history returns at least 2 snapshots after two trades

### ai-trading-assistant
Requirement: POST /api/chat returns reply and actions with live prices in the prompt; trades auto-execute with validation errors surfaced; parser yields clean text; ChatAssistant shows Trade Fill badges and never renders raw JSON.
Level: integration
Test file: finally/backend/tests/test_llm.py
Bead ID: fin-94f
Phase: ai-trading-assistant
Scenarios:
- "buy 1 AAPL" returns 200 with one trade action (ok true, AAPL, buy, quantity 1); GET /api/portfolio shows the position and reduced cash
- "sell 1 AAPL" with no holdings returns ok false with a no-short-selling detail and no state change
- buy exceeding cash returns ok false with insufficient-cash detail
- watchlist add PYPL persists; remove deletes it
- assistant chat_messages row stores actions JSON
- prompt passed to the client contains AAPL ($190.50) style prices for each watchlist ticker
- identical messages give identical replies (mock determinism); empty message returns 422
- parser: multi-key extraction, action JSON converted to a confirmation, stringified JSON unwrapped, malformed input handled
- frontend: ChatAssistant.test.tsx covers sanitization and the loading state
Assertions:
- status 200 and reply is non-empty plain text without leading {
- actions[0].type equals trade, ok equals true, quantity equals 1
- cash and positions unchanged for rejected actions
- prompt string contains "AAPL ($"

### application-polish
Requirement: page.tsx mounts all eleven UI modules at once; chat, SSE, navigation and MVP journeys work; the page has no console errors and no /_next/static 404s.
Level: ui
Test file: finally/test/specs/navigation.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- all eleven modules are visible at once (Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, ChatAssistant)
- click AAPL then MSFT; chart switches and the active row is highlighted
- chat.spec.ts: type "buy 1 AAPL", click Send, see the Trade Fill badge and an updated cash value
- sse.spec.ts: prices change within 5s; reconnects after a forced disconnect
- mvp.spec.ts: full user journey
Assertions:
- aria-label and data-testid locators are visible
- badge text contains "Trade Fill" and BUY 1 AAPL
- no console errors and no 404 responses for /_next/static assets
- status indicator returns to connected after reconnect

### testing-release
Requirement: full verification passes: backend pytest with LLM_MOCK=true and the Chromium project with zero failed and zero skipped tests; the golden path runs buy, watch, sell and snapshot advance; the dashboard shows real content.
Level: ui
Test file: finally/test/e2e.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- load dashboard; FinAlly heading, $10,000 cash, connection-status and ten tickers visible
- buy a position; it appears in the positions table and heatmap
- sell it; P&L history snapshot count advances
- dashboard.spec.ts covers composition and dark background
- backend: test_api.py covers status codes, response shapes and error handling
Assertions:
- rendered text matches $10,000 and the ten ticker symbols
- /api/portfolio/history length increases after the sell
- zero failed, zero skipped, zero console errors
