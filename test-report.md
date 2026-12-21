# Test Review — watchlist-market-ui

## Summary
Phase verify exited 0 (6 pytest passed; `npm run build` green). Repaired spec `finally/test/specs/watchlist.spec.ts` covers 8 of 9 scenarios. The SSE flash scenario is not adequately covered. Future phases deferred.

## Per-requirement results

### Re-add AAPL does not duplicate — PASS
- Test file: finally/test/specs/watchlist.spec.ts
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":42,"excerpt":"    await expect(page.getByTestId(\"watchlist-row-AAPL\")).toHaveCount(1);"}

### Price matches $[\d,.]+ — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":55,"excerpt":"        return texts.some((t) => /\$[\\d,.]+/.test(t));"}

### Price flashes green/red after SSE push — FAIL
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":66,"excerpt":"    await expect(flash.first()).toBeAttached({ timeout: 10000 });"}
- Notes: The test only checks that a `green` or `red` class is attached somewhere in the AAPL row. It does not trigger or observe an SSE push, and it does not check that the class changes on a price element. Static colour classes would satisfy it.

### Sparkline SVG per row — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":77,"excerpt":"      await expect(rows.nth(i).locator(\"svg\").first()).toBeVisible();"}

### Header FinAlly heading and connection status — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":84,"excerpt":"    await expect(header).toContainText(\"FinAlly\");"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":85,"excerpt":"    await expect(page.getByTestId(\"connection-status\")).toBeVisible();"}

### Sidebar landmark visible — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":90,"excerpt":"    await expect(page.getByTestId(\"sidebar\")).toBeVisible();"}

### MarketOverview 10 tiles, price change within 5s — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":96,"excerpt":"    await expect(tiles).toHaveCount(10);"}
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":102,"excerpt":"      .not.toBe(initial);"}

### PriceChart label switches AAPL to MSFT — PASS
- Evidence: {"file":"finally/test/specs/watchlist.spec.ts","line":114,"excerpt":"    await expect(chart.getByText(\"AAPL\", { exact: true })).toHaveCount(0);"}

## Overall assessment
Failure. Repair the flash scenario in finally/test/specs/watchlist.spec.ts: trigger or wait for an SSE price update, then assert the price element's class transitions to the green or red flash class and back. Owning bead: fin-82q.
