# Test Review — application-polish

## Summary
Finding re-check on finally/test/specs/navigation.spec.ts (owning bead fin-tel). Configured phase verify run in this step; Playwright suites were not executed by that verify, so runtime pass/fail is not established here. Coverage is judged from the assertions on disk. Completed and future phases checked for file existence only and deferred per scope.

## Per-requirement results
### application-polish — PENDING (see findings)
- Test file: finally/test/specs/navigation.spec.ts
- Verify result: phase verify command output above (VERIFY_EXIT)
- Notes: the prior findings are addressed as follows.

#### Finding 1: all eleven modules must render together
- The test loops over ten data-testid modules (header, sidebar, watchlist, market-overview, price-chart, portfolio-summary, positions-table, portfolio-heatmap, pnl-chart, trading-panel) and asserts AI assistant (ChatAssistant) by label, giving eleven.
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":39,"excerpt":"await expect(page.getByTestId(id)).toBeVisible();"}
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":41,"excerpt":"await expect(page.getByLabel(\"AI assistant\")).toBeVisible();"}

#### Finding 2: AAPL then MSFT chart switch and active-row highlight
- The second test no longer has a conditional fallback. It asserts the AAPL chart, the active class, the inactive MSFT row, then the MSFT switch and the AAPL chart count dropping to zero.
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":60,"excerpt":"await expect(aaplRow).toHaveClass(/bg-gray-800/);"}
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":66,"excerpt":"await expect(msftRow).toHaveClass(/bg-gray-800/);"}

#### Finding 3: console errors and failed /_next/static responses
- collectFailures attaches console, pageerror, and response listeners. Both tests assert empty arrays at the end.
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":45,"excerpt":"expect(failures.consoleErrors).toEqual([]);"}
- Evidence: {"file":"finally/test/specs/navigation.spec.ts","line":46,"excerpt":"expect(failures.staticFailures).toEqual([]);"}

## Overall assessment
The repaired spec file addresses all three findings in its assertions. Runtime coverage is not proven by the configured verify. The data-testid diagnostic above shows whether the module test IDs exist in the frontend source. If they are missing, the spec cannot pass at runtime.
