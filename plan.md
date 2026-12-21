# Implementation plan — core-market-infrastructure

## Scope

Active phase: `core-market-infrastructure`. This plan covers only the 10 `required_files` of this phase. Later phases (database, portfolio, watchlist UI, trading, LLM, polish, release) own their own beads and are out of scope.

Shared verification gate (run by the polecat, not by planning):
`test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run pytest tests/test_market.py -q)`

## Bead status at planning time (from bd list --limit=0 --all)

| Bead | Path | Status |
|------|------|--------|
| fin-oma | finally/backend/app/market/base.py | open |
| fin-8ez | finally/backend/app/market/cache.py | open |
| fin-e0q | finally/backend/app/market/simulator.py | in_progress |
| fin-aru | finally/backend/app/market/massive_client.py | open |
| fin-b08 | finally/backend/app/market/poller.py | open |
| fin-yxs | finally/backend/app/market/stream.py | open |
| fin-7s7 | finally/backend/app/market/__init__.py | closed |
| fin-wbt | finally/backend/app/api/routes_stream.py | open |
| fin-82v | finally/backend/tests/test_market.py | closed |
| fin-qvz | finally/backend/uv.lock | open |

Closed beads (fin-7s7, fin-82v) are reopened by `gt rig sync-planning fin` only if their file is missing or stubbed. Do not reopen them from planning, and do not create duplicates.

## Queue order

Unresolved work comes first, in dependency order: base, cache, simulator, massive client, poller, stream, then the entrypoint-facing package and route, the test module, and the lockfile last. No bead is placed ahead of a bead it imports.

## Bead map

### fin-oma: finally/backend/app/market/base.py
- Scope: `MarketDataProvider` abstract interface (`start`, `stop`, `add_ticker`, `remove_ticker`, `tickers`) shared by simulator and Massive providers.
- Architecture: Module / bead ownership table, `finally/backend/app/market/base.py`; SPEC Core Market Infrastructure.
- Interfaces: `class MarketDataProvider(ABC)` exactly as architecture.md defines it.
- Depends on: <none>
- Consumed by: finally/backend/app/market/cache.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/poller.py, finally/backend/app/market/__init__.py
- Acceptance:
  - Defines the provider interface only; no GBM math and no network code in this file.
  - Importing the module has no side effects.
- Verify: `test -f finally/backend/app/market/base.py && (cd finally/backend && uv run python -m py_compile app/market/base.py)`

### fin-8ez: finally/backend/app/market/cache.py
- Scope: shared in-memory `PriceCache` holding the latest quote per ticker.
- Architecture: Module / bead ownership table, `finally/backend/app/market/cache.py` (`class PriceCache`: `update`, `get`, `all`).
- Interfaces: `PriceCache.update(ticker, price, timestamp=None) -> dict`, `PriceCache.get(ticker) -> dict | None`, `PriceCache.all() -> dict`.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/poller.py, finally/backend/app/market/stream.py, finally/backend/app/api/routes_stream.py
- Acceptance:
  - Stores the latest quote per ticker and exposes it to readers.
  - Tracks `previous_price` so `change`, `change_percent` and `direction` are derived.
- Verify: `test -f finally/backend/app/market/cache.py && (cd finally/backend && uv run python -m py_compile app/market/cache.py)`

### fin-e0q: finally/backend/app/market/simulator.py
- Scope: GBM simulator, `class SimulatorProvider(MarketDataProvider)`. Bead is in_progress; the polecat continues it, planning does not reopen or close it.
- Architecture: Module / bead ownership table, `finally/backend/app/market/simulator.py`; GBM simulator in Core Market Infrastructure.
- Interfaces: `SimulatorProvider(MarketDataProvider)` with the base-class methods.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/__init__.py, finally/backend/app/market/poller.py, finally/backend/tests/test_market.py
- Acceptance:
  - Produces strictly positive GBM prices for each watched ticker, changing across successive ticks.
  - Makes no HTTP calls.
  - Emits quotes carrying ticker, price, previous_price, change, change_percent, timestamp and direction.
- Verify: `test -f finally/backend/app/market/simulator.py && (cd finally/backend && uv run python -m py_compile app/market/simulator.py)`

### fin-aru: finally/backend/app/market/massive_client.py
- Scope: Massive REST client, `class MassiveProvider(MarketDataProvider)`.
- Architecture: Module / bead ownership table, `finally/backend/app/market/massive_client.py`; no GBM math in this file.
- Interfaces: `MassiveProvider(MarketDataProvider)` with the base-class methods.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/__init__.py, finally/backend/tests/test_market.py
- Acceptance:
  - Construction does not call the network.
  - Parses a Massive REST payload into the same quote shape as the simulator (ticker, price, previous_price, change, change_percent, timestamp, direction).
  - Makes no GBM calculation.
- Verify: `test -f finally/backend/app/market/massive_client.py && (cd finally/backend && uv run python -m py_compile app/market/massive_client.py)`

### fin-b08: finally/backend/app/market/poller.py
- Scope: `async def run_market_task(provider, cache)` and the 30-second snapshot loop helper.
- Architecture: Module / bead ownership table, `finally/backend/app/market/poller.py`; background market task started by the lifespan hook.
- Interfaces: `run_market_task(provider: MarketDataProvider, cache: PriceCache) -> None`; snapshot helper `DEFAULT_SNAPSHOT_INTERVAL = 30.0`.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/cache.py, finally/backend/app/market/simulator.py
- Consumed by: finally/backend/app/market/__init__.py, finally/backend/app/main.py
- Acceptance:
  - Starts the provider and writes its output into the cache on a fixed interval.
  - Stops the provider cleanly when cancelled.
  - A single failed fetch does not exit the loop.
- Verify: `test -f finally/backend/app/market/poller.py && (cd finally/backend && uv run python -m py_compile app/market/poller.py)`

### fin-yxs: finally/backend/app/market/stream.py
- Scope: `def price_event_stream(cache) -> AsyncIterator[str]` producing SSE frames.
- Architecture: Module / bead ownership table, `finally/backend/app/market/stream.py`; SSE frame format from docs/specs/market-data.md §5.
- Interfaces: `price_event_stream(cache: PriceCache, interval: float = 0.5) -> AsyncIterator[str]`.
- Depends on: finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/routes_stream.py
- Acceptance:
  - Each tick emits a named `event: price` frame and an unnamed `data:` frame per ticker.
  - The JSON payload includes ticker, price, previous_price, change, change_percent, timestamp and direction.
  - The stream stays open and keeps emitting.
- Verify: `test -f finally/backend/app/market/stream.py && (cd finally/backend && uv run python -m py_compile app/market/stream.py)`

### fin-7s7: finally/backend/app/market/__init__.py
- Scope: package exports and `def select_provider(cache, env) -> MarketDataProvider`. Bead is closed; sync reopens it only if this file is missing or stubbed.
- Architecture: Module / bead ownership table, `finally/backend/app/market/__init__.py`.
- Interfaces: `select_provider(cache, env) -> MarketDataProvider`; re-exports `MarketDataProvider`, `PriceCache`, `SimulatorProvider`, `MassiveProvider`, `price_event_stream`, `run_market_task`, `run_snapshot_task`.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/poller.py, finally/backend/app/market/stream.py
- Consumed by: finally/backend/app/main.py, finally/backend/tests/test_market.py
- Acceptance:
  - Unset or empty `MASSIVE_API_KEY` selects `SimulatorProvider`.
  - Non-empty `MASSIVE_API_KEY` selects `MassiveProvider`.
  - Importing the package does not pull in DB or portfolio modules.
- Verify: `test -f finally/backend/app/market/__init__.py && (cd finally/backend && uv run python -m py_compile app/market/__init__.py)`

### fin-wbt: finally/backend/app/api/routes_stream.py
- Scope: `router` (FastAPI `APIRouter`) with `GET /api/stream/prices`.
- Architecture: Module / bead ownership table, `finally/backend/app/api/routes_stream.py`; HTTP table row for `/api/stream/prices`.
- Interfaces: `router` returns `StreamingResponse(price_event_stream(cache), media_type="text/event-stream")`, with the cache read from `request.app.state.price_cache`.
- Depends on: finally/backend/app/market/stream.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/__init__.py, finally/backend/tests/test_market.py
- Acceptance:
  - Route path is exactly `/api/stream/prices`, media type `text/event-stream`.
  - Reads the cache from `request.app.state.price_cache`.
  - Adds no GBM or provider logic.
- Verify: `test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run python -m py_compile app/api/routes_stream.py)`

### fin-82v: finally/backend/tests/test_market.py
- Scope: behavioural tests for the market layer and the SSE route. Bead is closed; sync reopens it only if this file is missing or stubbed.
- Architecture: Unit tests section, `finally/backend/tests/test_market.py`; SPEC acceptance for Core Market Infrastructure.
- Interfaces: none (test module).
- Depends on: finally/backend/app/market/__init__.py, finally/backend/app/api/routes_stream.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/cache.py
- Consumed by: <none>
- Acceptance:
  - With `MASSIVE_API_KEY` unset, a TestClient request to `GET /api/stream/prices` receives at least one `event: price` frame and one unnamed `data:` frame with ticker, price, previous_price, change, change_percent, timestamp and direction.
  - With a non-empty key, `select_provider` returns `MassiveProvider`; the test makes no network call.
  - `SimulatorProvider` yields strictly positive prices that change across ticks.
  - A fixture Massive payload maps to the same quote shape, with expected ticker and price asserted.
  - Both providers satisfy `MarketDataProvider` (isinstance/issubclass checks).
  - `PriceCache.update`, `get` and `all` return the most recent values.
- Verify: `(cd finally/backend && uv run pytest tests/test_market.py -q)`

### fin-qvz: finally/backend/uv.lock
- Scope: lockfile for the backend Python project, generated by `uv sync`.
- Architecture: Planned file layout, `finally/backend/uv.lock`; owned here as a required file by core-market-infrastructure.
- Interfaces: none.
- Depends on: <none> (consumes `finally/backend/pyproject.toml` from project-foundation, which is already on disk and not a bead in this phase)
- Consumed by: <none>
- Acceptance:
  - `finally/backend/uv.lock` exists and is consistent with `finally/backend/pyproject.toml`.
  - Regenerated with `uv sync` after the market dependencies are present.
- Verify: `test -f finally/backend/uv.lock`

## Future considerations
- Anything outside this phase belongs to its own phase. Nothing is added to these beads.
