# Test Plan — FinAlly

## Requirements → tests

### project-foundation
Requirement: GET /api/health returns {"status": "ok"}; GET / serves the Next.js static export at finally/frontend/out/index.html or returns a 503 diagnostic when it is missing, never a placeholder.
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: fin-lbx
Phase: project-foundation
Scenarios:
- /api/health responds 200 with status ok
- GET / with export missing returns 503 with a diagnostic body (no placeholder page served)
- GET / with export present returns 200 with the exported finally/frontend/out/index.html content
- exported index.html contains the "FinAlly" heading text from the Next.js skeleton in finally/frontend/app/page.tsx and layout.tsx
- finally/frontend/next.config.js sets output 'export' so npm run build writes finally/frontend/out/index.html
- npm run build in finally/frontend succeeds and produces index.html (static-export/build gate from the phase qa_verify_command)
- create_app in finally/backend/app/main.py mounts FRONTEND_OUT_DIR, defaulting to parents[2] / "frontend" / "out"
Assertions:
- health JSON equals {"status": "ok"} with status 200
- GET / with export present has HTTP status 200 and content type text/html
- 503 body names the missing index.html and is not a placeholder page
- export response body contains the string "FinAlly" in a heading element
- export response contains exported markup and no placeholder text
- finally/frontend/out/index.html exists after the build step

### project-foundation-support
Requirement: SQLite schema creates the six SPEC tables; lazy seed inserts user default with cash_balance 10000.0 and ten default watchlist tickers without duplicating rows on re-run; Dockerfile, docker-compose.yml, .env.example, start/stop scripts, next-env.d.ts, and db/.gitkeep exist with the SPEC-specified contents.
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-eg2
Phase: project-foundation-support
Scenarios:
- schema.sql applies to an empty SQLite database via the sqlite3 module and creates all six SPEC tables
- re-applying schema.sql is idempotent (CREATE ... IF NOT EXISTS)
- seed inserts user default and the ten default tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX
- second seed run leaves row counts unchanged
- test_schema.py reads schema.sql directly and does not import finally/backend/app/db/connection.py
- seed.py does not import finally/backend/app/db/connection.py (architecture.md:361)
- finally/Dockerfile (static text check): stage 1 FROM node:20-slim AS frontend-builder; stage 2 FROM python:3.12-slim
- finally/Dockerfile copies the export with COPY --from=frontend-builder into /app/frontend/out
- finally/Dockerfile runs uv sync --no-dev, sets PATH to /app/backend/.venv/bin, declares EXPOSE 8010, and uses ENTRYPOINT uvicorn app.main:app --host 0.0.0.0 --port 8010 with no separate CMD
- finally/docker-compose.yml publishes 8010:8010 and mounts the finally-data volume at /app/db
- finally/.env.example lists MASSIVE_API_KEY, LLM_MOCK, OPENROUTER_API_KEY, and FRONTEND_OUT_DIR with empty or placeholder values only, no real secrets
- finally/scripts/start_mac.sh and finally/scripts/stop_mac.sh exist, pass bash -n, and reference port 8010 and docker compose
- finally/db/.gitkeep exists as the host volume placeholder
- finally/frontend/next-env.d.ts exists after npm run build and is generated tool output, not handwritten
Assertions:
- table name set equals the six SPEC tables
- users_profile row id default has cash_balance 10000.0
- watchlist tickers equal the ten default symbols
- row counts unchanged after reseed
- seed.py and test_schema.py contain no import of connection.py
- Dockerfile text contains the exact FROM, COPY --from, EXPOSE, ENTRYPOINT, uv sync --no-dev, and PATH lines
- docker-compose.yml contains 8010:8010 and finally-data:/app/db
- .env.example contains each of the four variable names and no non-placeholder secret values
- start_mac.sh and stop_mac.sh contain port 8010 and docker compose
- finally/db/.gitkeep exists and next-env.d.ts exists after build

### core-market-infrastructure
Requirement: MarketDataProvider interface with GBM simulator, Massive REST parser, shared PriceCache, and background poller; GET /api/stream/prices emits named event: price frames and data: lines.
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: pending
Phase: core-market-infrastructure
Scenarios:
- simulator prices stay positive and change between ticks
- Massive response parsing maps REST payload to price updates
- both providers conform to the MarketDataProvider interface
- PriceCache update and get return the latest value
- SSE stream frames carry event: price and data: lines
Assertions:
- every simulated price is greater than zero
- parsed Massive price equals the fixture value
- isinstance checks pass for both providers
- cache get returns the most recent update
- SSE frame text starts with event: price

### database-portfolio-engine
Requirement: market-order buy and sell with zero fees, weighted average cost, no short selling; invalid trades return 4xx with state unchanged; snapshots every 30s and after each trade; routes GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history.
Level: integration
Test file: finally/backend/tests/test_portfolio_api.py
Bead ID: pending
Phase: database-portfolio-engine
Scenarios:
- buy updates cash, quantity, and weighted average cost
- sell reduces quantity and removes the row at zero
- selling more than owned is rejected
- buy exceeding cash is rejected
- snapshot records total_value = cash + sum(quantity * price)
- API routes return 200, 4xx, and history shapes
Assertions:
- cash and avg_cost match hand-computed values
- rejected trades leave cash and positions unchanged
- snapshot total_value matches the expected figure
- invalid trade returns 4xx with an error message

### watchlist-market-ui
Requirement: GET /api/watchlist, POST /api/watchlist with {ticker}, and DELETE /api/watchlist/{ticker}; duplicate adds create no duplicate rows; the UI adds and removes tickers through real controls.
Level: integration
Test file: finally/backend/tests/test_watchlist_api.py
Bead ID: pending
Phase: watchlist-market-ui
Scenarios:
- list returns the ten default tickers with latest prices
- add PYPL then list includes PYPL
- duplicate add of AAPL does not create a second row
- remove AAPL then list has nine tickers
- finally/test/specs/watchlist.spec.ts types PYPL, clicks add, and sees PYPL; clicks remove on AAPL
Assertions:
- status codes match route contract
- ticker count equals 10 before and 9 after removal
- UI row text shows PYPL and AAPL is absent after removal

### portfolio-visualisation-trading
Requirement: PortfolioSummary, TradingPanel, PositionsTable, PnlChart, and PortfolioHeatmap render real values; buy and sell through the trade panel update cash, positions, and P&L.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: pending
Phase: portfolio-visualisation-trading
Scenarios:
- buy 10 AAPL through the trade panel and see qty 10 in positions
- sell 5 AAPL and see qty 5 with cash increased
- insufficient cash shows an error and cash is unchanged
- portfolio.spec.ts verifies heatmap rectangles and P&L chart data points
- finally/backend/tests/test_trading_flow.py covers the end-to-end API trade flow
Assertions:
- cash decreases by 10 times the AAPL price after buy
- positions table row shows AAPL with quantity 10
- error message is visible and cash text is unchanged
- heatmap contains SVG or canvas rectangles

### ai-trading-assistant
Requirement: POST /api/chat injects live prices and portfolio context, returns clean text plus executed actions, auto-executes trades and watchlist changes, and is deterministic under LLM_MOCK=true.
Level: integration
Test file: finally/backend/tests/test_llm.py
Bead ID: pending
Phase: ai-trading-assistant
Scenarios:
- "buy 1 AAPL" returns 200 with one trade action ok true and updates the portfolio
- "sell 1 AAPL" with no holdings returns ok false and leaves state unchanged
- buy exceeding cash returns ok false with insufficient-cash detail
- watchlist add PYPL persists and remove deletes it
- chat_messages assistant row stores actions JSON
- prompt contains live price string such as AAPL ($190.50)
- identical messages give identical replies; empty message returns 422
- parser handles multi-key JSON, stringified JSON, and injected completions
- finally/frontend/components/ChatAssistant.test.tsx covers sanitization and Trade Fill rendering
Assertions:
- response reply is non-empty and never raw JSON
- actions entries match ticker, side, quantity, and ok fields
- GET /api/portfolio reflects the executed fill
- empty message status is 422

### application-polish
Requirement: the composed page mounts all eleven UI modules; the chat auto-executes a trade with a Trade Fill badge; polish and Windows scripts are delivered; no console or asset 404 errors.
Level: ui
Test file: finally/test/specs/navigation.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- all eleven modules are visible on the dashboard
- clicking AAPL switches the chart to AAPL and highlights the row
- chat.spec.ts types "buy 1 AAPL", clicks Send, and sees the Trade Fill badge with updated cash
- sse.spec.ts confirms price cells change and the stream reconnects after a forced disconnect
- no console errors or /_next/static 404 responses
Assertions:
- chart heading text contains AAPL after the click
- Trade Fill badge text is visible and cash text changed
- price text changes within 5 seconds
- zero console errors and zero asset 404s

### testing-release
Requirement: full pytest and Chromium suites pass with zero failures and zero skips; the golden path and dashboard render real content; API status codes and shapes are verified.
Level: ui
Test file: finally/test/e2e.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- golden path: load dashboard, buy position, see it in table and heatmap, sell, and see the P&L snapshot advance
- dashboard.spec.ts shows FinAlly heading, $10,000 cash, connection indicator, and ten tickers
- finally/backend/tests/test_api.py checks status codes, response shapes, and error handling
- playwright run uses --project=chromium and never --list
Assertions:
- heading text FinAlly is visible
- cash text contains $10,000 on fresh load
- positions and heatmap reflect the bought quantity
- P&L snapshot count increases after the trade
