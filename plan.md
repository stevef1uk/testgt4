# Implementation plan — core-market-infrastructure

## Scope

Active phase: `core-market-infrastructure`. This plan covers only the 10 `required_files` for this phase. Later phases (database, portfolio, watchlist UI, trading, LLM, polish, release) get their own beads and are out of scope here.

Shared verification gate (polecat runs this; planning does not): `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run pytest tests/test_market.py -q)`

Queue order: unresolved work first. Bead `fin-oma` (in progress) and `fin-82v` (closed, reopen via sync if its file is stubbed) are placed where their dependents need them.

## Bead map

### fin-oma: finally/backend/app/market/base.py
- Scope: `MarketDataProvider` abstract interface (price fetch and stream contract) shared by simulator and Massive providers.
- Architecture: `finally/backend/app/market/base.py` in the Module / bead ownership table; SPEC Core Market Infrastructure.
- Interfaces: `MarketDataProvider` interface exactly as architecture.md defines it.
- Depends on: <none>
- Consumed by: finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/cache.py, finally/backend/app/market/poller.py, finally/backend/app/market/__init__.py
- Acceptance:
  - Defines the provider interface only; no GBM math and no network code in this file.
  - Imports succeed with no side effects.
- Verify: `test -f finally/backend/app/market/base.py && (cd finally/backend && uv run python -m py_compile app/market/base.py)`

### fin-e0q: finally/backend/app/market/simulator.py
- Scope: GBM simulator implementing `MarketDataProvider` (SimulatorProvider).
- Architecture: `finally/backend/app/market/simulator.py`; GBM simulator in Core Market Infrastructure.
- Interfaces: `SimulatorProvider` implementing `MarketDataProvider` from base.py.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/__init__.py, finally/backend/app/market/poller.py
- Acceptance:
  - Produces price updates for each ticker using GBM; no external network calls.
  - Price events carry ticker, price, previous_price, change, change_percent, timestamp and direction.
- Verify: `test -f finally/backend/app/market/simulator.py && (cd finally/backend && uv run python -m py_compile app/market/simulator.py)`

### fin-aru: finally/backend/app/market/massive_client.py
- Scope: Massive REST client implementing `MarketDataProvider` (MassiveProvider).
- Architecture: `finally/backend/app/market/massive_client.py`; Massive REST client in Core Market Infrastructure.
- Interfaces: `MassiveProvider` implementing `MarketDataProvider` from base.py.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/__init__.py
- Acceptance:
  - Constructed from a non-empty `MASSIVE_API_KEY`; construction does not call the network.
  - Maps REST responses to the same price event shape as the simulator.
- Verify: `test -f finally/backend/app/market/massive_client.py && (cd finally/backend && uv run python -m py_compile app/market/massive_client.py)`

### fin-8ez: finally/backend/app/market/cache.py
- Scope: in-memory shared `PriceCache` holding latest price per ticker.
- Architecture: `finally/backend/app/market/cache.py`; shared `PriceCache`.
- Interfaces: `PriceCache` with update and read methods named in architecture.md.
- Depends on: finally/backend/app/market/base.py
- Consumed by: finally/backend/app/market/poller.py, finally/backend/app/market/stream.py, finally/backend/app/api/routes_stream.py
- Acceptance:
  - Stores the latest price event per ticker and exposes it to readers.
  - Tracks previous_price so direction and change can be derived.
- Verify: `test -f finally/backend/app/market/cache.py && (cd finally/backend && uv run python -m py_compile app/market/cache.py)`

### fin-yxs: finally/backend/app/market/stream.py
- Scope: `price_event_stream(cache)` async generator producing SSE frames.
- Architecture: `finally/backend/app/market/stream.py`; SSE frame format.
- Interfaces: `price_event_stream(cache)` as named in architecture.md.
- Depends on: finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/routes_stream.py
- Acceptance:
  - Emits named `event: price` frames and unnamed `data:` frames with the JSON fields listed in the test contract.
  - Stream stays open and emits on each cache update.
- Verify: `test -f finally/backend/app/market/stream.py && (cd finally/backend && uv run python -m py_compile app/market/stream.py)`

### fin-b08: finally/backend/app/market/poller.py
- Scope: background poller/simulator task that writes provider output into `PriceCache`.
- Architecture: `finally/backend/app/market/poller.py`; background market task started by lifespan.
- Interfaces: an async start/run entry point taking a provider and a cache, as named in architecture.md.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/cache.py, finally/backend/app/market/simulator.py
- Consumed by: finally/backend/app/market/__init__.py
- Acceptance:
  - Pulls from the selected provider on a fixed interval and updates the cache.
  - Survives a single failed fetch without exiting the loop.
- Verify: `test -f finally/backend/app/market/poller.py && (cd finally/backend && uv run python -m py_compile app/market/poller.py)`

### fin-7s7: finally/backend/app/market/__init__.py
- Scope: `select_provider` env-driven selection.
- Architecture: `finally/backend/app/market/__init__.py`; `select_provider`.
- Interfaces: `select_provider` as named in architecture.md.
- Depends on: finally/backend/app/market/base.py, finally/backend/app/market/simulator.py, finally/backend/app/market/massive_client.py, finally/backend/app/market/poller.py
- Consumed by: finally/backend/app/main.py, finally/backend/tests/test_market.py
- Acceptance:
  - Empty or unset `MASSIVE_API_KEY` selects the simulator.
  - Non-empty key selects `MassiveProvider`.
- Verify: `test -f finally/backend/app/market/__init__.py && (cd finally/backend && uv run python -m py_compile app/market/__init__.py)`

### fin-wbt: finally/backend/app/api/routes_stream.py
- Scope: `GET /api/stream/prices` SSE route.
- Architecture: `finally/backend/app/api/routes_stream.py`; `router` as an `APIRouter`.
- Interfaces: `router` (FastAPI `APIRouter`) returning `StreamingResponse(price_event_stream(cache), media_type="text/event-stream")`, reading cache from `request.app.state.price_cache`.
- Depends on: finally/backend/app/market/stream.py, finally/backend/app/market/cache.py
- Consumed by: finally/backend/app/api/__init__.py, finally/backend/tests/test_market.py
- Acceptance:
  - Route path is exactly `/api/stream/prices` with media type `text/event-stream`.
  - Reads the cache from `request.app.state.price_cache`.
- Verify: `test -f finally/backend/app/api/routes_stream.py && (cd finally/backend && uv run python -m py_compile app/api/routes_stream.py)`

### fin-82v: finally/backend/tests/test_market.py
- Scope: behavioural tests for the market layer and SSE route.
- Architecture: `finally/backend/tests/test_market.py`; behavioural acceptance for this phase.
- Interfaces: none (test module).
- Depends on: finally/backend/app/market/__init__.py, finally/backend/app/api/routes_stream.py
- Consumed by: <none>
- Acceptance:
  - With `MASSIVE_API_KEY` unset, the simulator is selected and a TestClient request to `GET /api/stream/prices` receives at least one `event: price` frame and an unnamed `data:` frame carrying ticker, price, previous_price, change, change_percent, timestamp and direction.
  - With a non-empty key, `MassiveProvider` is selected; the test makes no network call.
  - SimulatorProvider (fin-e0q) produces strictly positive GBM prices for every ticker, and those prices change across successive ticks, with no network calls.
  - Massive response parsing (fin-aru) maps a fixture Massive payload to the same price event shape as the simulator (ticker, price, previous_price, change, change_percent, timestamp, direction), with expected ticker and price values asserted and no network call.
  - SimulatorProvider (fin-e0q) and MassiveProvider (fin-aru) satisfy the MarketDataProvider interface: isinstance/issubclass checks pass against the base class in finally/backend/app/market/base.py (fin-oma).
  - PriceCache (fin-8ez) update, get and all return the most recent values.
- Verify: `(cd finally/backend && uv run pytest tests/test_market.py -q)`

### fin-qvz: finally/backend/uv.lock
- Scope: lockfile for the backend Python project, regenerated after the market dependencies are added.
- Architecture: `finally/backend/uv.lock`; generated by `uv sync` from project-foundation.
- Interfaces: none.
- Depends on: finally/backend/pyproject.toml (project-foundation)
- Consumed by: <none>
- Acceptance:
  - `uv.lock` exists and is consistent with `pyproject.toml`.
- Verify: `test -f finally/backend/uv.lock`

## Future considerations
- Nothing outside this phase. Later-phase features belong to their own phases.
