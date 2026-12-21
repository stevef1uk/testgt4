# Test Review — Database & Portfolio Engine

## Summary
All in-scope tests pass; phase verify passed (exit 0). Future phases deferred.

## In-scope phases
- project-foundation (completed): finally/backend/tests/test_health.py present, non-empty.
- project-foundation-support (completed): finally/backend/tests/test_schema.py present, non-empty.
- core-market-infrastructure (completed): finally/backend/tests/test_market.py present, non-empty.
- database-portfolio-engine (active): test_portfolio.py and test_portfolio_api.py present, substantive.

## Phase verify
`test -f finally/backend/app/db/__init__.py && test -f finally/backend/app/db/connection.py && test -f finally/backend/app/portfolio/__init__.py && test -f finally/backend/app/portfolio/repository.py && test -f finally/backend/app/portfolio/engine.py && test -f finally/backend/app/portfolio/snapshots.py && test -f finally/backend/app/api/schemas.py && test -f finally/backend/app/api/routes_portfolio.py && test -f finally/backend/tests/test_portfolio.py && test -f finally/backend/tests/test_portfolio_api.py && (cd finally/backend && uv run pytest tests/test_portfolio.py tests/test_portfolio_api.py -q)`
-> 32 passed, exit 0.

## Per-requirement results (active phase)
### Market-order trade engine — PASS
- finally/backend/tests/test_portfolio.py
- Buy deducts cash / creates position / trade row; weighted average cost; zero fee;
  insufficient cash rejected without mutation; non-positive qty, unknown ticker, invalid side
  rejected; sell credits cash and removes position at zero; partial sell keeps avg cost;
  short selling rejected without mutation; total value + snapshot recorded after trade.
- Verify result: passed (32 passed).

### Portfolio API routes — PASS
- finally/backend/tests/test_portfolio_api.py
- test_router_defines_exactly_the_canonical_routes; GET /api/portfolio (empty + marked-to-market);
  POST /api/portfolio/trade buy/sell success shapes; rejections return 4xx with error and no
  state change; request validation errors; GET /api/portfolio/history (empty list and one
  snapshot per trade chronologically).
- Verify result: passed.

## Deferred (out of scope)
watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish,
testing-release — deferred to their delivery phases. No future-phase test files required here.

## Overall assessment
Phase verify green. In-scope test files exist, contain real assertions (no TODO/FIXME/assert True),
and cover every requirement row of the active phase database-portfolio-engine. PASS.
