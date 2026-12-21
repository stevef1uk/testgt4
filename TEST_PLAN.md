# Test Plan — FinAlly

## Requirements → tests

### project-foundation
Requirement: FastAPI app via create_app in finally/backend/app/main.py serves GET /api/health returning {"status": "ok"}; GET / serves the Next.js static export or a 503 diagnostic, never a placeholder.
Level: integration
Test file: finally/backend/tests/test_health.py
Bead ID: closed
Phase: project-foundation
Scenarios:
- GET /api/health returns 200 with status "ok".
- GET / with the export missing returns 503 with a diagnostic body.
- GET / with the export present returns the real index.html.
Assertions:
- Status codes 200 and 503 match the spec.
- Decoded JSON body equals {"status": "ok"} for health.
- Content type of / is text/html when the export exists.

### project-foundation-support
Requirement: SQLite schema (schema.sql) and idempotent lazy seed (seed.py) create user default with cash 10000.0 and the ten default watchlist tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX; support artifacts next-env.d.ts, Dockerfile, docker-compose.yml, .env.example, macOS start/stop scripts, and db/.gitkeep exist as specified.
Level: unit
Test file: finally/backend/tests/test_schema.py
Bead ID: fin-8ho (seed.py, in progress; owns the test_schema.py companion that also exercises schema.sql)
Phase: project-foundation-support
Scenarios:
- schema.sql applied to an empty sqlite3 database creates exactly the six spec tables.
- schema.sql applied a second time to the same database raises no error and leaves the table set unchanged (script idempotency).
- seed creates user default with cash 10000.0.
- seed creates exactly the ten default watchlist tickers.
- Re-running seed (second and third calls) does not duplicate rows or change cash.
- finally/frontend/next-env.d.ts exists after the frontend build and is referenced by finally/frontend/tsconfig.json.
- finally/Dockerfile and finally/docker-compose.yml exist; compose file references the finally/db volume path.
- finally/.env.example exists and declares every environment variable named in SPEC.md.
- finally/scripts/start_mac.sh and finally/scripts/stop_mac.sh exist and have the executable bit set.
- finally/db/.gitkeep exists so the database directory is tracked.
Assertions:
- Table names set equals the six spec tables after each schema application.
- Second schema application produces no exception and an identical sqlite_master table list.
- Cash value equals 10000.0 and user row count equals 1.
- Watchlist ticker set equals the ten defaults and row count equals 10 after repeated seeds.
- Each listed artifact path exists (Path.exists is True); start_mac.sh and stop_mac.sh pass os.access X_OK.
- .env.example key set is a superset of the variable names listed in SPEC.md.

### core-market-infrastructure
Requirement: MarketDataProvider interface, GBM simulator, Massive REST client, shared PriceCache, background poller, and GET /api/stream/prices SSE emitting named price events and data frames.
Level: unit
Test file: finally/backend/tests/test_market.py
Bead ID: closed
Phase: core-market-infrastructure
Scenarios:
- GBM simulator produces positive prices that move between ticks.
- Massive response parsing maps a sample payload to price records.
- SimulatorProvider and MassiveProvider conform to MarketDataProvider.
- PriceCache update and get return the latest price.
Assertions:
- All simulated prices are greater than zero.
- Parsed Massive price equals the sample value.
- Provider classes are subclasses of MarketDataProvider.
- Cache get returns the most recent update for a ticker.

### database-portfolio-engine
Requirement: Repository CRUD for six tables; market-order trade engine with zero fees, weighted average cost, no short selling; 4xx on invalid trades with unchanged state; snapshots every 30s and after each trade; routes GET /api/portfolio, POST /api/portfolio/trade, GET /api/portfolio/history.
Level: integration
Test file: finally/backend/tests/test_portfolio_api.py
Bead ID: closed
Phase: database-portfolio-engine
Scenarios:
- GET /api/portfolio returns cash, positions, total value, and unrealized P&L.
- POST /api/portfolio/trade buy and sell update positions and cash.
- Overselling and insufficient cash return 4xx and leave state unchanged.
- GET /api/portfolio/history returns snapshots after trades.
Assertions:
- Response keys match PortfolioResponse.
- Cash after buy equals previous cash minus quantity times price.
- Weighted average cost matches the hand-computed value.
- Rejected trade responses have status 4xx and identical portfolio state.

### watchlist-market-ui
Requirement: Watchlist routes GET /api/watchlist, POST /api/watchlist, DELETE /api/watchlist/{ticker}; duplicate adds create no duplicate rows.
Level: integration
Test file: finally/backend/tests/test_watchlist_api.py
Bead ID: closed
Phase: watchlist-market-ui
Scenarios:
- GET /api/watchlist lists the ten default tickers with latest prices.
- POST /api/watchlist adds a new ticker.
- Duplicate POST does not create a second row.
- DELETE /api/watchlist/{ticker} removes the ticker.
Assertions:
- Status codes 200 or 201 for add and 200 for delete.
- Ticker count increases by one after a new add and is unchanged after a duplicate.
- Removed ticker is absent from the subsequent GET response.

### portfolio-visualisation-trading
Requirement: PortfolioSummary, TradingPanel, PositionsTable, PnlChart, and PortfolioHeatmap render live values with the spec data-testid values; buy and sell flows update cash, positions, and P&L; rejections show inline errors.
Level: ui
Test file: finally/test/specs/trading.spec.ts
Bead ID: fin-vh4 (trading.spec.ts), fin-5cj (portfolio.spec.ts), fin-xvk (backend companion finally/backend/tests/test_trading_flow.py)
Phase: portfolio-visualisation-trading
Scenarios:
- Buying 10 AAPL through the trade panel decreases cash by 10 times the fill price and shows a positions row with quantity 10 and the weighted average cost equal to the fill price.
- Buying 5 more AAPL at a different price recomputes weighted average cost: (10*p1 + 5*p2) / 15, asserted against the rendered two-decimal $ value.
- Selling 5 AAPL reduces the position to 5 and increases cash by 5 times the fill price.
- Buying 999999 shows an error in trade-status and leaves cash unchanged.
- Selling 999999 shows an error and leaves the position unchanged.
- The positions table shows ticker, quantity, and average cost after AAPL is bought.
- The heatmap contains one rectangle per position after a buy; rectangle width or area scales with market value.
- The P&L chart has ordered data points after two trades: snapshot values follow trade order and the last point equals the summary total value.
- Fresh start: total value $10,000.00 and zero data rows in the positions table (no placeholder or empty-state row).
- Backend: a buy reduces cash by quantity times price, a sell increases cash, oversell and insufficient cash return 4xx with unchanged state, and each trade adds one snapshot in history order.
- TradingPanel: ticker field is populated from the watchlist; quick-select buttons 1, 5, 10, 50 set the quantity input to the preset value.
- TradingPanel: a successful buy shows ticker, quantity, and fill price in trade-status; a rejected trade leaves the quantity input at the entered value.
- PortfolioSummary: unrealized P&L renders with a sign and a green or red tint class matching its value.
- PortfolioHeatmap: a losing position uses the loss colour class; a gaining position uses the gain colour class.
Assertions:
- Cash and position values are asserted as rendered $ amounts and quantities, not only visibility.
- Weighted average cost asserted as the hand-computed decimal value, not merely present.
- trade-status text contains the server error on rejection.
- P&L history values are asserted in snapshot order, with the count increasing by one per trade.
- Fresh start shows $10,000.00 total value and locator count of zero data rows in positions-table tbody.
- Successful buy confirmation in trade-status contains the ticker, quantity, and fill price.
- Rejected trade leaves the quantity input at the entered value.
- Unrealized P&L text carries a sign (+ or -) and a tint class matching its sign.
- Positions table price cells match a $X.XX pattern.
- Backend assertions compare decoded JSON values and status codes.

### ai-trading-assistant
Requirement: POST /api/chat injects live prices and portfolio state, returns clean natural-language text (never raw {...} JSON), auto-executes valid trades and watchlist changes, reports validation errors without changing state, and is deterministic under LLM_MOCK=true with fallback from LiteLLM to direct OpenRouter HTTP.
Level: integration
Test file: finally/backend/tests/test_llm.py
Bead ID: fin-94f (test_llm.py), fin-1bs (prompts.py), fin-ae9 (parser.py), fin-6jx (chat_service.py), fin-3nv (routes_chat.py), fin-1rp (client.py), fin-bim (llm/__init__.py), fin-dsp (ChatAssistant.tsx), fin-byu (ChatAssistant.test.tsx), fin-c3t (chat.page.ts)
Phase: ai-trading-assistant
Scenarios:
- Prompt context: build_messages with watchlist prices renders each ticker as TICKER ($price) and includes portfolio cash with thousands separators.
- Multi-key parser extracts message text from reply, response, message, or content keys and extracts a trade from an action-shaped object into ParsedReply.trade.
- Malformed replies (broken JSON, fenced JSON, unparseable text) fall back to clean text with no raw JSON braces and trade=None, watchlist_actions=[].
- Trade validation errors (insufficient cash, overselling) are reported in the reply and leave cash and positions unchanged.
- Duplicate watchlist add creates no duplicate rows; removal of an absent ticker changes no state.
- LLM_MOCK=true: two calls to call_llm with identical input return identical output without network access.
- LiteLLM forced to raise: call_llm falls back to the direct OpenRouter HTTP path.
- POST /api/chat: missing message returns 422; valid message returns 200 with message and actions array; executed trades appear in actions.
- User and assistant messages persist in chat_messages with actions JSON.
- ChatAssistant.test.tsx (frontend companion): stringified JSON reply renders as plain text with no braces; loading state shows while pending.
Assertions:
- Prompt string contains "FinAlly, an AI trading assistant" and "AAPL ($190.50)"-style two-decimal price lines.
- Parsed message contains no raw curly-brace JSON for multi-key, action-shaped, fenced, and malformed inputs.
- Parsed trade dict has ticker, side, and quantity keys matching the input action.
- Invalid trade produces an error entry in actions or reply text and no change to cash or position rows.
- Two mock calls with the same input return identical strings.
- Route status codes are 200 for valid body and 422 for missing message.
- Chat history row count increases by two per turn with actions JSON stored.

### application-polish
Requirement: The composed page mounts all eleven UI modules with no console or asset 404 errors; chat, SSE, navigation, and MVP journeys work in the browser.
Level: ui
Test file: finally/test/specs/navigation.spec.ts
Bead ID: pending
Phase: application-polish
Scenarios:
- Header, Sidebar, Watchlist, MarketOverview, PriceChart, PortfolioSummary, PositionsTable, PortfolioHeatmap, PnlChart, TradingPanel, and ChatAssistant are visible after load.
- Navigating the dashboard produces no console errors and no 404 asset responses.
- Chat message sent with LLM_MOCK=true shows a Trade Fill badge after an auto-executed trade.
Assertions:
- Each module locator is visible and contains rendered content.
- Console error list is empty.
- Chat response text contains no raw JSON.

### testing-release
Requirement: Full pytest suite and Chromium Playwright run pass with zero failures and zero skips; golden path buy, sell, and P&L snapshot advance verified end-to-end.
Level: ui
Test file: finally/test/e2e.spec.ts
Bead ID: pending
Phase: testing-release
Scenarios:
- Load dashboard, buy a position, see it in the positions table and heatmap, sell it, and confirm the P&L history snapshot advances.
- Backend API suite in finally/backend/tests/test_api.py covers status codes and response shapes.
Assertions:
- Positions table and heatmap show the bought ticker before the sell and not after.
- History entry count increases after trades.
- Backend status codes and response keys match the contracts.
