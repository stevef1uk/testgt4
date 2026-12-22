# Test Plan — FinAlly

## Requirements → tests

### project-foundation
Requirement: GET /api/health returns 200 with {"status": "ok"}; GET / serves the Next.js static export index.html, or a 503 diagnostic when the export is missing, never a placeholder page.
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- /api/health via TestClient returns the exact health body
- GET / with exported index.html present returns the exported HTML
- GET / with the export missing returns 503 with a diagnostic and no placeholder markup
- importing app.main loads no app.db or app.market module
Assertions:
- /api/health status 200 and decoded JSON equals {"status": "ok"}
- GET / status 200 with content-type text/html when index.html exists
- GET / status 503 when index.html is missing; body names the missing export

### project-foundation-support
Requirement: schema.sql creates the six tables; seed.py lazily seeds user "default" with cash_balance 10000.0 and the ten default watchlist tickers, without importing app.db.connection.
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- applying schema.sql to an in-memory sqlite3 database creates all six tables
- running seed twice does not duplicate rows
- watchlist seed equals AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX
- duplicate (user_id, ticker) watchlist insert is rejected
Assertions:
- sqlite_master table names include all six tables
- users_profile cash_balance equals 10000.0 for id "default"
- watchlist ticker set equals the ten default tickers
- sqlite3.IntegrityError raised on duplicate watchlist insert

### core-market-infrastructure
Requirement: MarketDataProvider interface, GBM simulator, Massive REST parsing, shared PriceCache, env-driven select_provider, and GET /api/stream/prices emitting named "event: price" frames and unnamed "data:" frames.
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

### database-portfolio-engine
Requirement: repository CRUD; market-order trade engine with zero fees, weighted average cost, no short selling, and 4xx rejection that leaves state unchanged; snapshots after each trade and every 30s; routes GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history.
Level: integration
Test file: finally/backend/tests/test_portfolio.py, finally/backend/tests/test_portfolio_api.py
Bead ID: fin-9ak, fin-ufq
Phase: database-portfolio-engine
Scenarios:
- test_portfolio.py: repeated buys produce weighted avg_cost; partial sell keeps avg_cost; full sell removes the position row
- test_portfolio.py: insufficient cash, oversell and non-positive quantity are rejected
- test_portfolio.py: post-trade snapshot equals cash plus sum(quantity times price); init_db is idempotent
- test_portfolio_api.py: POST /api/portfolio/trade returns 200 for a valid fill and 4xx for a rejected one with unchanged state
- test_portfolio_api.py: GET /api/portfolio returns positions, cash, total value and unrealized P&L; GET /api/portfolio/history returns snapshots in ascending recorded_at order
- test_portfolio_api.py: missing ticker, invalid side or non-positive quantity returns 4xx and leaves state unchanged
Assertions:
- avg_cost equals the weighted average of fills
- cash_balance equals 10000 minus quantity times fill price for a buy
- rejected trades return 4xx; positions and cash identical before and after
- history entries are ordered ascending by recorded_at

### watchlist-market-ui
Requirement: GET, POST and DELETE /api/watchlist (duplicate adds create no duplicate rows); Header, Sidebar, MarketOverview, Watchlist and PriceChart render live prices, support add and remove, and select a ticker.
Level: ui
Test file: finally/backend/tests/test_watchlist_api.py, finally/test/specs/watchlist.spec.ts
Bead ID: fin-5g5, fin-82q
Phase: watchlist-market-ui
Scenarios:
- backend: list, add, duplicate add and remove return the documented status codes; no duplicate row
- UI: type PYPL and click add; the PYPL row appears
- UI: remove AAPL; nine rows remain
- UI: re-add AAPL; exactly one AAPL row
- UI: clicking a ticker updates the price chart label
Assertions:
- GET /api/watchlist via page.request includes PYPL after add and excludes AAPL after remove
- watchlist row count is 9 after removal and exactly 1 AAPL row after re-add
- price text matches $[\d,.]+
- chart label shows the clicked ticker symbol

### portfolio-visualisation-trading
Requirement: PortfolioSummary, TradingPanel, PositionsTable, PnlChart and PortfolioHeatmap render real values; buy and sell through the trading panel update cash, positions and P&L; insufficient cash and overselling show errors.
Level: ui
Test file: finally/backend/tests/test_trading_flow.py, finally/test/specs/trading.spec.ts, finally/test/specs/portfolio.spec.ts
Bead ID: fin-xvk, fin-vh4, fin-5cj
Phase: portfolio-visualisation-trading
Scenarios:
- backend (test_trading_flow.py): buy and sell math, P&L and snapshots
- UI: buy 10 AAPL through the trade panel; cash drops by 10 times price and positions table shows quantity 10
- UI: sell 5 AAPL; quantity falls to 5 and cash rises
- UI: buy 999999 shows an error and cash is unchanged
- UI: sell 999999 shows an error and the position is unchanged
- UI: heatmap contains SVG rectangles; P&L chart renders data
Assertions:
- cash-balance text matches the expected value after each trade
- positions-table row for AAPL shows quantity 10, then 5
- role="alert" error text is visible for rejected orders
- /api/portfolio/history returns at least 2 snapshots after two trades

### ai-trading-assistant
Requirement: POST /api/chat returns reply and actions with live prices in the prompt; trades auto-execute with validation errors surfaced; the parser yields clean text; ChatAssistant shows Trade Fill badges and never renders raw JSON.
Level: integration
Test file: finally/backend/tests/test_llm.py, finally/frontend/components/ChatAssistant.test.tsx
Bead ID: fin-94f, fin-5sz
Phase: ai-trading-assistant
Scenarios:
- test_llm.py (LLM_MOCK=true): "buy 1 AAPL" returns 200 with one trade action (ok true, AAPL, buy, quantity 1); GET /api/portfolio then shows the position and reduced cash
- "sell 1 AAPL" with no holdings returns ok false with a no-short-selling detail and no state change
- a buy exceeding cash returns ok false with an insufficient-cash detail
- watchlist add PYPL persists; remove deletes it
- the prompt passed to the client contains "AAPL ($" for each watchlist ticker
- identical messages give identical replies; empty message returns 422
- parser: multi-key extraction, action JSON converted to a confirmation, stringified JSON unwrapped, malformed input handled
- ChatAssistant.test.tsx: sanitization of raw JSON and the loading state
Assertions:
- status 200 and reply is non-empty plain text without a leading {
- actions[0].type equals trade, ok equals true, quantity equals 1
- cash and positions unchanged for rejected actions
- prompt string contains "AAPL ($"

### application-polish
Requirement: page.tsx mounts all eleven UI modules at once; chat, SSE, navigation and MVP journeys work; the page has no console errors and no /_next/static 404s.
Level: ui
Test file: finally/test/specs/navigation.spec.ts, finally/test/specs/sse.spec.ts, finally/test/specs/mvp.spec.ts
Bead ID: fin-tel, fin-eej, fin-1um
Phase: application-polish
Scenarios:
- navigation.spec.ts: all eleven modules (Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, ChatAssistant) are visible at once; clicking AAPL then MSFT switches the chart and highlights the active row
- sse.spec.ts: price cells change within 5s; the status indicator reconnects after a forced disconnect
- mvp.spec.ts: full user journey through watchlist, trade and portfolio in the UI
- mvp.spec.ts chat journey: type "buy 1 AAPL", click Send, see the Trade Fill badge and an updated cash value; reply is clean text
Assertions:
- aria-label and data-testid locators for all eleven modules are visible
- badge text contains "Trade Fill" and "BUY 1 AAPL"
- no console errors and no 404 responses for /_next/static assets
- status indicator returns to connected after reconnect
- price cell text changes between two samples taken at least 1s apart

### testing-release
Requirement: GET /api/health, GET/POST/DELETE /api/watchlist, GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history and POST /api/chat return the status codes, shapes and 4xx handling in docs/specs/api-contracts.md; the full backend pytest run and the Chromium project pass with zero failed and zero skipped tests; the dashboard renders real content (FinAlly heading, $10,000, connection status, ten tickers, dark background).
Level: ui
Test file: finally/backend/tests/test_api.py, finally/test/e2e.spec.ts, finally/test/specs/dashboard.spec.ts
Bead ID: fin-a45, fin-ylu, fin-73f
Phase: testing-release
Scenarios:
- test_api.py (LLM_MOCK=true): GET /api/health returns 200 with {"status": "ok"}
- test_api.py: GET /api/portfolio carries cash balance, total value, unrealized P&L and positions with ticker, quantity, avg cost, current price, unrealized P&L and % change
- test_api.py: GET /api/portfolio/history returns items with timestamp and total_value in ascending order
- test_api.py: invalid trades (insufficient cash, oversell, invalid side, non-positive quantity) return 4xx with a detail and leave cash and positions unchanged
- test_api.py: GET /api/watchlist returns 200 with a JSON list of items carrying ticker and numeric price; on a fresh database the ten default tickers are present
- test_api.py: POST /api/watchlist with a new valid ticker PYPL returns 200; a following GET /api/watchlist includes PYPL
- test_api.py: POST /api/watchlist with an existing ticker creates no duplicate; DELETE /api/watchlist/{ticker} removes it; POST /api/chat with an empty message returns 422
- test_api.py: POST /api/portfolio/trade with a valid buy of 1 AAPL returns 200 with a response decoding to an object whose ticker, side and quantity match the request; a following GET /api/portfolio shows the AAPL position
- test_api.py (LLM_MOCK=true): POST /api/chat with "buy 1 AAPL" returns 200 with a decoded object containing a non-empty plain-text reply and an actions array holding one trade action with ok true, ticker AAPL, side buy, quantity 1
- e2e.spec.ts golden path: load dashboard, buy a position, see it in positions table and heatmap, sell it, P&L history snapshot count advances
- dashboard.spec.ts: heading, cash balance, connection indicator and all ten ticker rows visible; body background is dark; the eleven modules are in the DOM
- Chromium run: the full Playwright run must print its final summary line (passed count equal to the total, 0 failed, 0 skipped) with no timeout; a run cut off mid-list is not evidence of success
- e2e.spec.ts webServer survival: the first test in the run probes /api/health and gets 200; a later test in the same run (after the first test has completed) probes /api/health again and gets 200 with the same backend still serving, so the uvicorn process started by webServer is not killed or restarted between tests
- e2e.spec.ts webServer survival at end of run: the final test in the file probes /api/health and GET / and both still return 200 after every earlier test has run
- webServer diagnostics: when the webServer process exits before the run completes, Playwright's output includes the captured uvicorn stderr and the run fails fast with a non-zero exit instead of hanging until timeout (verified by running the Chromium project with the port occupied and checking the reported error message)
- webServer stale port: when port 8010 is already held by a stale process and CI is set, the run fails with a port-in-use message rather than silently reusing that process (reuseExistingServer false)
Assertions:
- valid requests return exactly 200, including GET /api/watchlist, valid POST /api/watchlist (PYPL), valid POST /api/portfolio/trade and valid POST /api/chat; invalid trade, watchlist and chat requests return 4xx (empty chat message exactly 422)
- GET /api/watchlist decoded JSON is a list where each item has ticker (string) and price (number)
- POST /api/portfolio/trade valid buy decoded JSON has ticker "AAPL", side "buy", quantity 1 and a numeric price; cash_balance drops by quantity times that price on the next GET /api/portfolio
- POST /api/chat valid message decoded JSON has reply as a non-empty string not starting with "{" and actions as an array; actions[0].type equals "trade", ok equals true, quantity equals 1
- fresh database per run: the first GET /api/portfolio in a run returns cash_balance 10000 and no positions, and the watchlist returns exactly the ten default tickers, with no residue from a previous run
- fixture (finally/test/fixtures/base.ts): the page fixture resolves only after the connection-status indicator reports connected (SSE open); a test never starts with the stream disconnected
- Playwright webServer: the server is started with a fresh database (finally/db/finally.db removed) and Playwright waits for HTTP 200 on /api/health before the first test; relative page.goto and request calls resolve against baseURL; reuseExistingServer is false when CI is set
- every 4xx body has a non-empty detail field; key order and whitespace are not compared
- cash_balance and positions identical before and after each rejected trade
- rendered text contains "FinAlly" and "$10,000" and the ten ticker symbols
- body background-color luminance below 0.2
- /api/portfolio/history length increases after the sell
- zero console errors during load; Playwright final summary reports zero failed and zero skipped
- harness: docker-compose.test.yml starts from a fresh finally-data volume and tears it down, so every run begins from the default seed
- harness: webServer lifecycle in playwright.config.ts starts uvicorn, waits on /api/health, and uses baseURL for all relative navigation
- webServer lifecycle: backend stays alive for the whole run, including after the first test completes; mid-run exit surfaces captured stdout/stderr and a clear failure; a stale process on port 8010 with CI set produces a port-in-use failure, not a silent reuse
- test mapping: survival assertions live in finally/test/e2e.spec.ts; exit and stale-port diagnostics are checked by the Chromium run in testing-release (playwright.config.ts is configuration, not a test file)
