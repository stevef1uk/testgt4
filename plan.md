# Implementation plan

Active delivery phase: `core-market-infrastructure`. This plan covers only the nine paths in that phase's `required_files`. Later phases (database, portfolio, watchlist, UI, LLM, polish, testing) get their own beads when they become active.

## Bead map

Execution order follows real dependencies (`Depends on:`). Open beads with unresolved work come first. Already-closed beads whose files exist on disk come last. `finally/backend/app/market/__init__.py` is a bare package marker with no re-exports, so it has no import-time dependency on sibling modules.

### fin-oma: finally/backend/app/market/base.py
- Scope: Abstract `MarketDataProvider` base class with `start`, `stop`, `add_ticker`, `remove_ticker`. No price generation and no HTTP in this file.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/base.py`; Requirements `core-market-infrastructure`.
- Interfaces: `class MarketDataProvider(ABC)` with abstract async methods `start(self) -> None`, `stop(self) -> None`, `add_ticker(self, ticker: str) -> None`, `remove_ticker(self, ticker: str) -> None`.
- Depends on: `<none>`.
- Consumed by: `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/poller.py`, `finally/backend/tests/test_market.py`.
- Acceptance:
  - `MarketDataProvider` cannot be instantiated directly (abstract).
  - Exposes exactly the four abstract methods named in architecture.md.
  - Contains no price generation and no HTTP calls.
- Verify: `cd finally/backend && uv run python -c "import app.market.base"`

### fin-8ez: finally/backend/app/market/cache.py
- Scope: Shared in-memory `PriceCache` that holds the latest price per ticker. Used by the simulator or Massive provider, the poller and the SSE stream.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/cache.py`; Requirements `core-market-infrastructure`.
- Interfaces: `class PriceCache` with `update(ticker: str, price: float) -> None`, `get(ticker: str) -> float | None`, `all() -> dict[str, float]`.
- Depends on: `<none>`.
- Consumed by: `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/poller.py`, `finally/backend/app/market/stream.py`, `finally/backend/tests/test_market.py`.
- Acceptance:
  - `update` followed by `get` returns the stored price; an unknown ticker returns `None`.
  - `all()` returns a snapshot copy of all tickers and prices.
  - No provider logic in this file.
- Verify: `cd finally/backend && uv run python -c "import app.market.cache"`

### fin-e0q: finally/backend/app/market/simulator.py
- Scope: `SimulatorProvider(MarketDataProvider)` generating GBM prices for watched tickers. This is the default data source when `MASSIVE_API_KEY` is unset.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/simulator.py`; SPEC market-data section (GBM simulator).
- Interfaces: `class SimulatorProvider(MarketDataProvider)` implementing `start`, `stop`, `add_ticker`, `remove_ticker`; writes generated prices into the `PriceCache` it is given.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache`).
- Consumed by: `finally/backend/tests/test_market.py`.
- Acceptance:
  - Subclasses `MarketDataProvider` and implements all four abstract methods.
  - Generates positive prices that change over successive ticks (GBM output, not a constant).
  - Makes no HTTP calls.
- Verify: `cd finally/backend && uv run python -c "import app.market.simulator"`

### fin-aru: finally/backend/app/market/massive_client.py
- Scope: `MassiveProvider(MarketDataProvider)` polling the Massive REST API. Selected when `MASSIVE_API_KEY` is non-empty. Parses REST responses into `PriceCache` updates.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/massive_client.py`; SPEC market-data section (Massive REST poller).
- Interfaces: `class MassiveProvider(MarketDataProvider)` implementing `start`, `stop`, `add_ticker`, `remove_ticker`; the constructor takes the API key and a `PriceCache`.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache`).
- Consumed by: `finally/backend/tests/test_market.py`.
- Acceptance:
  - Subclasses `MarketDataProvider` and implements all four abstract methods.
  - Response parsing turns a Massive-shaped payload into `{ticker: price}` updates. Tests use recorded payloads, not live network calls.
  - Contains no GBM math.
- Verify: `cd finally/backend && uv run python -c "import app.market.massive_client"`

### fin-b08: finally/backend/app/market/poller.py
- Scope: Background market task `async def run_market_task(provider, cache)` that drives the selected provider and keeps the cache fresh. Hosts the 30s snapshot loop helper. No routes.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/poller.py`; HTTP + entrypoint integration step 4 (background market task).
- Interfaces: `async def run_market_task(provider: MarketDataProvider, cache: PriceCache) -> None`.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache`).
- Consumed by: `finally/backend/tests/test_market.py`.
- Acceptance:
  - `run_market_task` drives `provider.start()` and keeps updating `cache` until cancelled.
  - Cancellation calls `provider.stop()` and returns cleanly.
  - No route definitions in this file.
- Verify: `cd finally/backend && uv run python -c "import app.market.poller"`

### fin-yxs: finally/backend/app/market/stream.py
- Scope: SSE generator `def price_event_stream(cache) -> AsyncIterator[str]` backing `GET /api/stream/prices`. Emits named `event: price` frames and unnamed `data:` frames.
- Architecture: Module / bead ownership table row for `finally/backend/app/market/stream.py`; Requirements `core-market-infrastructure`.
- Interfaces: `def price_event_stream(cache) -> AsyncIterator[str]` (verbatim from architecture.md) yielding SSE-formatted strings.
- Depends on: `finally/backend/app/market/cache.py` (`PriceCache`).
- Consumed by: `finally/backend/tests/test_market.py`.
- Acceptance:
  - Named frames: each price update is emitted as `event: price` followed by a `data:` line carrying JSON prices.
  - Unnamed frames: each price update also emits an unnamed `data:` frame (no `event:` line) carrying the same JSON prices, as architecture.md requires.
  - Frames are produced from `PriceCache` contents, not from a provider directly.
  - No routing or FastAPI decorators in this file.
- Verify: `cd finally/backend && uv run python -c "import app.market.stream"`

### fin-qvz: finally/backend/uv.lock
- Scope: Lockfile for the backend `uv` project. It must match `finally/backend/pyproject.toml` and install the locked dependencies used by the market tests. The file is owned by this phase as a required file.
- Architecture: Planned file layout (backend); Delivery phases (`core-market-infrastructure` required_files); Docker & Deployment (lockfile copied into the runtime stage).
- Interfaces: not applicable (lockfile, not source).
- Depends on: `<none>` (regenerated from the existing `finally/backend/pyproject.toml`).
- Consumed by: phase verification command (`uv run pytest tests/test_market.py`).
- Acceptance:
  - `finally/backend/uv.lock` exists and is non-empty.
  - `uv sync` in `finally/backend` completes without modifying the lock.
  - The lock resolves the test runner used by `finally/backend/tests/test_market.py`.
- Verify: `test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`

### fin-7s7: finally/backend/app/market/__init__.py
- Scope: Package marker for `finally/backend/app/market/`. Contains only a docstring. It does NOT re-export symbols from sibling modules. Importing `app.market` must not import any sibling module, so this bead has no dependency on the beads above.
- Architecture: `finally/backend/app/market/` section of architecture.md, Module / bead ownership table.
- Interfaces: none. Defines no symbols.
- Depends on: `<none>`.
- Consumed by: `finally/backend/tests/test_market.py` (package import).
- Acceptance:
  - `finally/backend/app/market/__init__.py` exists and is a real package marker. Its content is a docstring only, with no `import` statements and no `__all__` re-exports.
  - `cd finally/backend && uv run python -c "import app.market"` succeeds before any sibling module exists.
  - No HTTP calls, no GBM math, no route definitions in this file.
- Verify: `cd finally/backend && uv run python -c "import app.market"`

### fin-82v: finally/backend/tests/test_market.py
- Scope: Unit tests for the market package: GBM output properties, Massive response parsing, interface conformance of both providers, `PriceCache` semantics, SSE frame shape and poller cancellation.
- Architecture: Unit tests section (`finally/backend/tests/test_market.py`: GBM output, Massive response parsing, interface conformance).
- Interfaces: test-only; imports the symbols listed in the bead ownership table.
- Depends on: `finally/backend/app/market/__init__.py`, `finally/backend/app/market/base.py`, `finally/backend/app/market/cache.py`, `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/poller.py`, `finally/backend/app/market/stream.py`.
- Consumed by: phase verification command (`tests/test_market.py`).
- Acceptance:
  - Simulator test asserts generated prices are positive and vary across ticks.
  - Massive test feeds a recorded payload and asserts the parsed `{ticker: price}` mapping.
  - Conformance test asserts both providers are `MarketDataProvider` subclasses implementing all four methods.
  - Cache test asserts `update`/`get`/`all` behaviour, including `None` for an unknown ticker.
  - SSE test asserts both named `event: price` frames and unnamed `data:` frames are produced, each carrying a JSON payload of the PriceCache contents.
  - No trivial always-pass tests (`assert True`, bodies that only import).
- Verify: `cd finally/backend && uv run pytest tests/test_market.py -q`

## Phase context

Active delivery phase `core-market-infrastructure` only. Later phases start automatically after QA `all_passed`.

- Phase verification: `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`
- Out of scope for this phase: database, portfolio, watchlist routes, LLM, frontend components, Playwright specs, Docker harness, and `finally/backend/app/main.py` wiring. Those are deferred to their own phases.
