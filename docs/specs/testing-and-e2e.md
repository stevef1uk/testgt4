# FinAlly — Testing & Playwright E2E Specification

This document defines the unit testing strategy, Docker E2E harness, Playwright configuration, Page Objects, and mandatory test scenarios for **FinAlly**. It is linked from [SPEC.md](../../SPEC.md).

## 1. Unit Tests

- **Backend (`finally/backend/tests/`, pytest)**:
  - Market data (`test_market.py`): simulator GBM prices, Massive REST parsing, shared interface conformance.
  - Database & schema (`test_health.py`, `test_schema.py`): lazy init, schema tables, seed data, `/api/health`.
  - Portfolio & trading (`test_portfolio.py`, `test_portfolio_api.py`, `test_trading_flow.py`): buy/sell math, P&L, edge cases (selling more than owned rejected, insufficient cash rejected, selling at a loss), snapshot recording.
  - Watchlist (`test_watchlist_api.py`): list, add, duplicate handling, remove.
  - LLM (`test_llm.py` with `LLM_MOCK=true`): multi-key structured output parsing, malformed response handling, trade auto-execution & validation errors.
  - API integration (`test_api.py`): status codes, response shapes, error handling.
- **Frontend (`finally/frontend/`, React Testing Library)**:
  - Component rendering (`ChatAssistant.test.tsx`, etc.), price flash animation, watchlist CRUD, portfolio calculations, chat message sanitization & loading state.

## 2. E2E Infrastructure (`finally/test/`)

### Directory Layout
```text
test/
├── docker-compose.test.yml      # App + Playwright containers
├── playwright.config.ts         # Playwright configuration
├── package.json                 # @playwright/test, test utilities
├── e2e.spec.ts                  # Root smoke & end-to-end user journeys
├── fixtures/
│   └── base.ts                  # Shared fixtures (page, API helpers)
├── pages/
│   ├── dashboard.page.ts        # Page Object: main dashboard
│   ├── watchlist.page.ts        # Page Object: watchlist panel
│   ├── trade.page.ts            # Page Object: trade bar
│   ├── portfolio.page.ts        # Page Object: portfolio views
│   └── chat.page.ts             # Page Object: AI chat panel
├── api/
│   └── helpers.ts               # API test helpers (portfolio, watchlist, and seed state helpers)
└── specs/
    ├── dashboard.spec.ts        # Dashboard load, layout, connection status
    ├── watchlist.spec.ts        # Watchlist CRUD, live price updates
    ├── trading.spec.ts          # Buy/sell workflow, cash/position updates
    ├── portfolio.spec.ts        # Heatmap, P&L chart, positions table
    ├── chat.spec.ts             # AI chat, trade execution via chat
    ├── sse.spec.ts              # SSE streaming, reconnection
    ├── navigation.spec.ts       # Ticker selection, chart switching
    └── mvp.spec.ts              # Full happy-path smoke test
```

### Docker Compose Test Harness (`finally/test/docker-compose.test.yml`)
- `app.build.context` points at `..` (`finally/`) so the real multi-stage `Dockerfile` is built.
- `app` sets `LLM_MOCK=true` and healthchecks `curl -f http://localhost:8010/api/health`.
- `playwright` mounts `..:/app`, sets `BASE_URL=http://app:8010`, and runs `cd /app/test && npm install && npx playwright test --project=chromium`.

### Playwright Configuration (`finally/test/playwright.config.ts`)
- `baseURL`: `process.env.BASE_URL || 'http://localhost:8010'`
- `timeout`: 30s per test, 60s per assertion; `retries`: 1
- `projects`: `[{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }]`
- `reporter`: `[['html', { open: 'never' }], ['list']]`
- `webServer`:
  ```ts
  webServer: {
    command: 'cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8010',
    url: 'http://127.0.0.1:8010/api/health',
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  }
  ```

### Page Objects & Selector Rules
Every test uses Page Objects (`DashboardPage`, `WatchlistPage`, `TradePage`, `PortfolioPage`, `ChatPage`) and semantic locators (`getByRole`, `getByText`, `getByTestId`, `getByLabel`) — never raw CSS selectors (`page.locator('css-selector')`).

## 3. Mandatory E2E Test Scenarios

### Dashboard (`dashboard.spec.ts`)
| Test | Assertions |
|------|-----------|
| Fresh load shows dashboard | `getByText('FinAlly')` visible, `getByText('$10,000')` visible, page title contains `"FinAlly"` |
| Default watchlist renders 10 tickers | `AAPL`, `GOOGL`, `MSFT`, `AMZN`, `TSLA`, `NVDA`, `META`, `JPM`, `V`, `NFLX` all visible |
| Prices display with `$` prefix | At least one ticker row matches `\$[\d,.]+` |
| Connection status indicator present | `getByTestId('connection-status')` visible (green dot = connected) |
| Cash balance updates after trade | Decreases after buy; increases after sell |
| Layout is dark-themed | `body` background color close to `#0d1117` or `#1a1a2e` |
| Complete component composition | Simultaneously visible: `getByRole('heading', { name: 'FinAlly' })`, `connection-status`, `cash-balance`, `Watchlist`, `Market overview`, `/price chart/i`, `portfolio-summary`, `positions-table`, `trading-panel`, `Chat assistant` |

### Watchlist (`watchlist.spec.ts`)
| Test | Assertions |
|------|-----------|
| Add ticker via input | Type `"PYPL"`, click add → `getByText('PYPL')` appears |
| Remove ticker | Click remove on `AAPL` → `AAPL` disappears, 9 items remain |
| Price flash on update | After SSE push, price element briefly gets green/red CSS class |
| Sparkline renders | Each ticker row contains an SVG/canvas sparkline |
| Duplicate ticker rejected | Re-adding `"AAPL"` shows error or prevents duplicate |

### Trading (`trading.spec.ts`)
| Test | Assertions |
|------|-----------|
| Buy shares | Buy 10 `AAPL` → cash decreases by `10 × price`, position row shows qty 10 |
| Sell shares | Sell 5 `AAPL` → cash increases, position qty decreases to 5 |
| Insufficient cash rejected | Buy 999999 → error shown, cash unchanged |
| Sell more than owned rejected | Sell 999999 → error shown, position unchanged |
| Portfolio value updates | Total value updates after buy |
| Trade history recorded | 2 trades → `/api/portfolio/history` returns 2+ snapshots |

### Portfolio (`portfolio.spec.ts`)
| Test | Assertions |
|------|-----------|
| Positions table shows holdings | After buying `AAPL`, row shows ticker, qty, avg cost |
| Heatmap renders | `getByTestId('portfolio-heatmap')` contains SVG/canvas rectangles |
| Heatmap colors by P&L | Profitable = green tint, losing = red tint |
| P&L chart renders | `getByTestId('pnl-chart')` contains canvas/SVG with data points |
| Empty portfolio shows zero | Fresh start: `$10,000` total value, no position rows |

### AI Chat (`chat.spec.ts`)
| Test | Assertions |
|------|-----------|
| Send message | Type `"What's my portfolio value?"`, send → user message shown, input cleared |
| Receive response | Non-empty assistant text (never raw `{...}` JSON) |
| AI executes trade via chat | `"Buy 5 AAPL"` → confirmation + `✓ Trade Fill: BUY 5 AAPL` badge + portfolio updated |
| AI manages watchlist via chat | `"Add TSLA to watchlist"` → confirmed & present in watchlist |
| Mock mode deterministic | `LLM_MOCK=true` returns deterministic structure |
| Loading spinner visible | Thinking indicator (`Copilot is thinking...`) shown while pending |
| Full chat interactivity | Enter key and Send button both submit; thread auto-scrolls |

### SSE Streaming (`sse.spec.ts`)
| Test | Assertions |
|------|-----------|
| SSE connection established | `eventsource` connects, status turns green |
| Price updates arrive | Within 5s, at least one ticker price changes |
| Reconnection after disconnect | Server restart → SSE reconnects automatically, status returns green |
| Multiple tickers update | Within 10s, at least 3 tickers change price |

### Navigation (`navigation.spec.ts`)
| Test | Assertions |
|------|-----------|
| Click ticker selects chart | Click `AAPL` → chart displays `"AAPL"` |
| Switch ticker | Click `AAPL` then `MSFT` → chart switches to `MSFT` |
| Active ticker highlighted | Selected row has active visual indicator |

### Full Happy Path (`mvp.spec.ts`)
| Test | Assertions |
|------|-----------|
| Complete user journey | Load → 10 tickers → buy 5 `AAPL` → verify position → sell 3 `AAPL` → verify cash → add `PYPL` → remove `NFLX` → chat `"What's my portfolio?"` → verify reply → verify heatmap |

## 4. Test Data Management & Execution Rules

- `LLM_MOCK=true` is set in `docker-compose.test.yml` for all Playwright tests.
- Database is reset before each test file by recreating the test container / database volume (`docker compose -f test/docker-compose.test.yml down -v && docker compose -f test/docker-compose.test.yml up -d`), so **no reset route outside Section 8 / [api-contracts.md](api-contracts.md)** is required.
- Tests are isolated and never depend on state from prior test files.
- **Content Assertion Rule**: Tests MUST assert real rendered content (headings, ticker names, `$10,000`, portfolio figures, chat replies) — never HTTP 200 or `isVisible()` alone, and never placeholder text.
- **Browser Interaction Rule**: At least one mandatory E2E test must drive a real browser interaction (click/type/submit) and assert the resulting DOM/API state change.
- **Mandatory Execution (`--list` Forbidden)**: `npx playwright test --project=chromium` must execute all tests in Chromium to exit code 0 (zero failed, zero skipped, zero uncaught 404s for `/_next/static/*` or console errors).
