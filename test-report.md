# Test Review — watchlist-market-ui

## Summary
Phase verify exited 0 (VERIFY_EXIT=0): `pytest tests/test_watchlist_api.py -q` 6 passed; `npm run build` compiled and generated static pages. The Playwright spec `finally/test/specs/watchlist.spec.ts` is confirmed on disk but is not executed by the phase verify command, so its runtime pass is not established by this run. Future phases (portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release) are deferred.

## Per-requirement results
### Watchlist UI scenarios (fin-82q, finally/test/specs/watchlist.spec.ts) — PASS (file-level coverage)
- Test file: finally/test/specs/watchlist.spec.ts
- Verify result: file present; not exercised by phase verify
- Notes:
  - Re-add dedup: line 42 asserts `watchlist-row-AAPL` count is 1; line 44 asserts the API list has a single AAPL.
  - Dollar prices: line 55 checks `$` text in rows (regex on row text).
  - Sparkline: line 90 asserts an svg is visible in each row.
  - Header / connection status: line 97 asserts header contains `FinAlly`; line 98 asserts `connection-status` is visible.
  - Sidebar: line 103 asserts the sidebar is visible.
  - MarketOverview: line 109 asserts 10 tiles; line 115 asserts the first tile price changes within 5s.
  - PriceChart: line 126 asserts the chart shows MSFT after clicking MSFT; line 127 asserts AAPL is gone.
  - SSE flash (previously weak, now repaired): line 75 requires `text !== initialText` (a live text change) AND a `text-(green|red)-400` class in the same poll; line 79 asserts the poll resolves true. A static colour class alone cannot satisfy this because the text must change first.
  - Residual risk: the class check cannot distinguish a flash class from the direction colour that MarketOverview applies statically. It is only as strong as the Watchlist flash implementation, which this review did not inspect. The spec has not been run in this review.

## Evidence
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":42,"excerpt":"    await expect(page.getByTestId(\"watchlist-row-AAPL\")).toHaveCount(1);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":75,"excerpt":"      return text !== initialText && /text-(green|red)-400/.test(cls);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":79,"excerpt":"      .toBe(true);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":98,"excerpt":"    await expect(page.getByTestId(\"connection-status\")).toBeVisible();"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":103,"excerpt":"    await expect(page.getByTestId(\"sidebar\")).toBeVisible();"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":109,"excerpt":"    await expect(tiles).toHaveCount(10);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":115,"excerpt":"      .not.toBe(initial);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":126,"excerpt":"    await expect(chart.getByText(\"MSFT\", { exact: true })).toBeVisible();"}

## Overall assessment
The SSE flash finding is addressed at the test level: the poll now requires an observed live text change together with a green/red class, so static colour alone fails. The other findings are covered by real DOM assertions. Phase verify is green. Next step: the Playwright spec should be run against the live app to confirm the flash test passes at runtime.
