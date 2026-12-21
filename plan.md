# Implementation plan

Active phase: `core-market-infrastructure`. Required files: 10 paths listed below. Bead IDs come from `bd list --limit=0 ` output in this session. Later phases get their own beads and are not planned here.

## Bead map

Execution order: dependencies first (`Depends on:`), then remaining open work before already-closed beads. Shared gate: the phase verification command in the last section.

### fin-oma: finally/backend/app/market/base.py
- Scope: abstract `MarketDataProvider` with methods `start`, `stop`, `add_ticker`, `remove_ticker`. No price generation and no HTTP calls in this file.
- Architecture: `finally/backend/app/market/base.py` in Module / bead ownership table.
- Interfaces: `class MarketDataProvider(ABC)` with abstract `start()`, `stop()`, `add_ticker(ticker: str)`, `remove_ticker(ticker: str)`.
- Depends on: `<none>`
- Consumed by: finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/__init__.py
- Acceptance:
  - Instantiating `MarketDataProvider` directly raises `TypeError`.
  - `SimulatorProvider` and `MassiveProvider` both subclass `MarketDataProvider` (interface conformance is tested in finally/backend/tests/test_market.py).
  - File contains no GBM math and no `httpx`/`requests` import.
- Verify: `test -f finally/backend/app/market/base.py && (cd finally/backend && uv run python -m py_compile app/market/base.py)`

### fin-8ez: finally/backend/app/market/cache.py
- Scope: shared in-memory `PriceCache` with `update`, `get`, `all`.
- Architecture: `finally/backend/app/market/cache.py` in Module / bead ownership table.
- Interfaces: `class PriceCache` with `update(ticker, price, timestamp)`, `get(ticker)`, `all()`; each stored entry carries `previous_price`, `change`, `change_percent`, `direction`.
- Depends on: `<none>`
- Consumed by: finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/poller.py, finally/backend/app/market/stream.py, finally/backend/app/api/routes_stream.py
- Acceptance:
  - First `update("AAPL", 190.5, t)` stores `previous_price` equal to `price` and `direction` `flat`.
  - A second update to 191.0 yields `change` 0.5, `change_percent` ≈ 0.2625, `direction` `up`; a drop yields `direction` `down`.
  - `get` on an unknown ticker returns `None`; `all()` returns every ticker updated so far.
  - No provider logic in this file.
- Verify: `test -f finally/backend/app/market/cache.py && (cd finally/backend && uv run python -m py_compile app/market/cache.py)`

### fin-e0q: finally/backend/app/market/simulator.py
- Scope: `SimulatorProvider(MarketDataProvider)` using GBM price generation; no HTTP calls.
- Architecture: `finally/backend/app/market/simulator.py` in Module / bead ownership table.
- Interfaces: `class SimulatorProvider(MarketDataProvider)` with `start`, `stop`, `add_ticker`, `remove_ticker`; writes prices through `PriceCache.update`.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/market/__init__.py
- Acceptance:
  - Generated prices are positive floats and advance over repeated ticks for the seeded ten default tickers.
  - Adding a ticker makes it appear in `PriceCache.all()`; removing it removes it from later updates.
  - `SimulatorProvider` is selected only when `MASSIVE_API_KEY` is unset or empty (checked in finally/backend/tests/test_market.py).
  - Module does not import `httpx`, `requests`, or any Massive client.
- Verify: `test -f finally/backend/app/market/simulator.py && (cd finally/backend && uv run python -m py_compile app/market/simulator.py)`

### fin-aru: finally/backend/app/market/massive_client.py
- Scope: `MassiveProvider(MarketDataProvider)` polling the Massive REST API; no GBM math.
- Architecture: `finally/backend/app/market/massive_client.py` in Module / bead ownership table.
- Interfaces: `class MassiveProvider(MarketDataProvider)` constructed with the API key; parses Massive snapshot responses into `PriceCache.update` calls.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/market/poller.py, finally/backend/app/market/__init__.py
- Acceptance:
  - Constructing `MassiveProvider` with a non-empty key does not issue a network call (tests use no network).
  - Response parsing maps a snapshot payload to `PriceCache` entries with the ticker and last trade price.
  - Module contains no GBM math.
- Verify: `test -f finally/backend/app/market/massive_client.py && (cd finally/backend && uv run python -m py_compile app/market/massive_client.py)`

### fin-b08: finally/backend/app/market/poller.py
- Scope: `async def run_market_task(provider, cache)` background loop; no routes.
- Architecture: `finally/backend/app/market/poller.py` in Module / bead ownership table.
- Interfaces: `async def run_market_task(provider: MarketDataProvider, cache: PriceCache) -> None`.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/cache.py, finally/backend/app/market/massive_client.py
- Consumed by: finally/backend/app/main.py (lifespan hook, lazy import)
- Acceptance:
  - `run_market_task` calls `provider.start()` and keeps `cache` populated on each tick.
  - Cancelling the task calls `provider.stop()`.
  - No FastAPI route is defined in this module.
- Verify: `test -f finally/backend/app/market/poller.py && (cd finally/backend && uv run python -m py_compile app/market/poller.py)`

### fin-7s7: finally/backend/app/market/__init__.py
- Scope: `select_provider(cache, env)` env-driven provider selection; no routes and no FastAPI wiring.
- Architecture: `finally/backend/app/market/__init__.py` in Module / bead ownership table; HTTP + entrypoint item 3.
- Interfaces: `def select_provider(cache: PriceCache, env: Mapping[str, str]) -> MarketDataProvider`.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/main.py (lifespan hook, lazy import)
- Acceptance:
  - With `MASSIVE_API_KEY` unset, `select_provider` returns a `SimulatorProvider`.
  - With `MASSIVE_API_KEY` set to a non-empty string, it returns a `MassiveProvider` and no network call is made.
  - With `MASSIVE_API_KEY=""` (empty), it returns a `SimulatorProvider`.
- Verify: `test -f finally/backend/app/market/__init__.py && (cd finally/backend && uv run python -m py_compile app/market/__init__.py)`

### fin-wbt: finally/backend/app/api/routes_stream.py
- Scope: `router` (`APIRouter`) with `GET /api/stream/prices`; no GBM math and no provider logic.
- Architecture: `finally/backend/app/api/routes_stream.py` in Module / bead ownership table.
- Interfaces: `router = APIRouter()`; handler returns `StreamingResponse(price_event_stream(cache), media_type="text/event-stream")` with `cache = request.app.state.price_cache`.
- Depends on: finally/backend/app/market/stream.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/__init__.py (router registration), finally/backend/app/main.py
- Acceptance:
  - `GET /api/stream/prices` responds with `Content-Type: text/event-stream`.
  - The stream contains at least one named frame `event: price` and at least one unnamed `data:` frame (verified in finally/backend/tests/test_market.py using TestClient).
  - Each data payload is JSON with keys `ticker`, `price`, `previous_price`, `change`, `change_percent`, `timestamp`, `direction`.
  - `direction` is one of `up`, `down`, `flat`.
- Verify: `test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run python -m py_compile app/api/routes_stream.py)`

### fin-qvz: finally/backend/uv.lock
- Scope: lockfile generated by `uv sync` in project-foundation; owned here as a required file.
- Architecture: `finally/backend/uv.lock` in Planned file layout; Docker stage 2 COPY input.
- Interfaces: none (generated file).
- Depends on: finally/backend/pyproject.toml (from project-foundation)
- Consumed by: finally/Dockerfile (COPY in stage 2)
- Acceptance:
  - File exists and `uv sync` in finally/backend succeeds against it.
  - `uv.lock` is not hand-edited.
- Verify: `test -f finally/backend/uv.lock && (cd finally/backend && uv sync)`

### fin-yxs: finally/backend/app/market/stream.py
- Scope: `def price_event_stream(cache) -> AsyncIterator[str]` yielding SSE frames; no routing.
- Architecture: `finally/backend/app/market/stream.py` in Module / bead ownership table.
- Interfaces: `def price_event_stream(cache: PriceCache) -> AsyncIterator[str]`; yields `event: price\ndata: {json}\n\n` style frames.
- Depends on: finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/routes_stream.py
- Acceptance:
  - Each yielded frame is a string terminated by a blank line.
  - Frames include a named `event: price` line and a `data:` line whose JSON carries the seven required fields (ticker, price, previous_price, change, change_percent, timestamp, direction).
  - No FastAPI imports in this module.
- Verify: `test -f finally/backend/app/market/stream.py && (cd finally/backend && uv run python -m py_compile app/market/stream.py)`

### fin-82v: finally/backend/tests/test_market.py
- Scope: behavioural tests for this phase only (provider selection, SSE frames, cache semantics, interface conformance).
- Architecture: `finally/backend/tests/test_market.py` in Planned file layout; Requirements for core-market-infrastructure.
- Interfaces: pytest module; imports only this phase's modules.
- Depends on: all nine implementation paths above.
- Consumed by: phase verification command.
- Acceptance:
  - Test: `MASSIVE_API_KEY` unset → `select_provider` returns `SimulatorProvider`.
  - Test: non-empty `MASSIVE_API_KEY` → `MassiveProvider` returned, no network.
  - Test: TestClient `GET /api/stream/prices` receives at least one `event: price` frame and one unnamed `data:` frame with the seven JSON fields.
  - Test: `PriceCache.update` sets `direction` to `up`, `down`, or `flat` correctly.
  - Test: `MarketDataProvider` cannot be instantiated; concrete providers subclass it.
  - No `assert True` placeholders.
- Verify: `(cd finally/backend && uv run pytest tests/test_market.py -q)`

## Phase context

- Phase verification (run from town root after the rig is checked out):
  `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run pytest tests/test_market.py -q)`
- Integration contract: not required this phase. `finally/backend/app/main.py` lifespan wiring (`app.state.price_cache`, `select_provider`, `run_market_task`) is implemented as lazy imports inside the lifespan hook, as specified in architecture.md items 3 and 4.
- Later phases (`database-portfolio-engine`, etc.) are out of scope and are not planned here.

## Future considerations

- None for this phase.
