# Test Review — Core Market Infrastructure (active phase)

## Summary
Phase verify PASSED (18 passed in tests/test_market.py, exit 0), but tests are PARTIAL for the active phase: several planned scenarios/assertions in TEST_PLAN.md for `core-market-infrastructure` have no corresponding tests. Outcome: failure (test repair).

## Per-requirement results (in-scope active phase: core-market-infrastructure)

### base.py MarketDataProvider interface — PASS
- Test file: finally/backend/tests/test_market.py
- Covers abstract instantiation (TypeError), subclass checks for both providers, interface callable checks.

### simulator.py GBM — FAIL (partial)
- Test file: finally/backend/tests/test_market.py
- Present: seed prices realistic, positivity/change, direction field, event move, add/remove ticker.
- Missing planned coverage:
  - Determinism: "two simulator instances produce identical tick sequences with a fixed seed" — NO TEST.
  - Correlation: "tech tickers move same direction more often than not (shared market/tech factor) over multiple ticks" — NO TEST.
  - Default tick interval ~500ms (0.5) constant assertion — NOT ASSERTED.
  - `start` launches background task / `stop` cancels cleanly for simulator — NOT DIRECTLY TESTED (only indirectly via poller).

### massive_client.py Massive REST poller — FAIL (partial)
- Test file: finally/backend/tests/test_market.py
- Present: default poll_interval == 15.0, single-quote parse, multi-ticker parse, missing-field/empty payload no crash.
- Missing planned coverage:
  - Request universe: outbound requested ticker set = union of watched tickers, duplicate-free, reflects add/remove — _FakeSession does NOT capture params; NOT ASSERTED.
  - Malformed HTTP error paths: HTTP 500/429 (raise_for_status), non-JSON body, non-numeric price — NOT TESTED (only missing field + empty dict).
  - "Subsequent valid fixture still updates the cache after a malformed fixture" — NOT ASSERTED.
  - Configurable interval honoured in schedule — NOT ASSERTED beyond default 15.0.
  - `start`/`stop` lifecycle — NOT TESTED.

### cache.py PriceCache — PASS
- Test file: finally/backend/tests/test_market.py
- Covers update fields (price/previous_price/direction/timestamp), change arithmetic, up/down/flat direction, get unknown None, all() keyset.

### stream.py price_event_stream — FAIL (partial)
- Test file: finally/backend/tests/test_market.py
- Present: named frame contains `event: price` and data payload keys, direction value.
- Missing planned coverage:
  - The same emission ALSO yields an unnamed `data:` frame (no `event:` prefix) — assertion checks joined string only; does NOT assert one yielded frame is unnamed (frames[1] lacking `event:`).
  - Frame regex `^event: price\ndata: (.+)\n\n` and newline-safe serialization/termination — NOT ASSERTED.
  - Default emission interval constant in [0.5, 1.0] — NOT ASSERTED (test passes interval=0.01).

### poller.py run_market_task + 30s snapshot loop helper — FAIL (partial)
- Test file: finally/backend/tests/test_market.py
- Present: run_market_task populates cache and cancellation stops provider (indirect via _task is None / _running False).
- Missing planned coverage:
  - 30-second snapshot loop helper `run_snapshot_task`: default interval 30.0, callback invoked per interval, cancellable — NO TEST AT ALL.
  - "no leftover tasks in asyncio.all_tasks()" after cancellation — NOT ASSERTED.
  - Provider failure (exception during start/poll) does not hang or corrupt cache — NOT TESTED.

## Out-of-scope phases — DEFERRED
- project-foundation (test_health.py), project-foundation-support (test_schema.py): completed phases — files exist with substantive content (no depth audit per rules).
- database-portfolio-engine, watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release: DEFERRED (not evaluated; missing test files expected).

## Overall assessment
FAIL — phase verify green, but active-phase (core-market-infrastructure) planned tests are materially incomplete. Test repair required in finally/backend/tests/test_market.py; reopen bead fin-82v (test file owner) and coordinate with source beads fin-e0q (simulator), fin-aru (massive_client), fin-b08 (poller), fin-yxs (stream) if assertions expose missing behavior.
