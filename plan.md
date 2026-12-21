# Implementation plan — core-market-infrastructure

Active delivery phase: `core-market-infrastructure` (Core Market Infrastructure).
Scope is limited to the nine `required_files` paths below. Later-phase paths in
`architecture.md` (db, portfolio, api, llm, frontend, tests) are owned by their
own phases and are not planned here.

Phase verification gate (shared, run by QA/polecat):
`test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`

Because the gate is shared, the bead map below is also the execution queue:
unresolved implementation and verification debt comes first, and artifacts
that are already produced by tooling (`finally/backend/uv.lock`) come last.

## Bead map

### fin-oma: finally/backend/app/market/base.py
- Scope: Define the abstract market data provider interface shared by both data
  sources. Nothing else lives in this file (no price generation, no HTTP calls).
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/base.py` owns `class MarketDataProvider`
  (abstract: `start`, `stop`, `add_ticker`, `remove_ticker`); must not define
  price generation or HTTP calls. See also `docs/specs/market-data.md` §1
  ("Both the simulator ... and the Massive client ... implement the same abstract
  base class ... All downstream components ... are agnostic to the data source").
- Interfaces: `class MarketDataProvider` (abstract; abstract coroutine/async
  methods `start`, `stop`, `add_ticker`, `remove_ticker`, plus a `tickers` /
  tracked-ticker accessor used by the poller and cache wiring). `SimulatorProvider`
  and `MassiveProvider` subclass it; the constructor takes an optional callback
  or cache reference used by `run_market_task` in `poller.py`.
- Depends on: `<none>` (this is the interface root of the package).
- Consumed by: `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/poller.py`.
- Acceptance:
  - `finally/backend/app/market/base.py` defines `class MarketDataProvider` as an
    abstract base (ABC) exposing the four required operations `start`, `stop`,
    `add_ticker`, `remove_ticker`.
  - Instantiating `MarketDataProvider` directly raises `TypeError` (incomplete
    abstract methods), proving the interface is abstract.
  - `add_ticker` / `remove_ticker` track the set of tickers a provider streams,
    so the poller and the Massive client can read the union of watched tickers
    (`docs/specs/market-data.md` §3).
  - No GBM/price-generation logic and no HTTP/Massive calls in this file.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/base.py)`

### fin-e0q: finally/backend/app/market/simulator.py
- Scope: Built-in GBM price simulator, used whenever `MASSIVE_API_KEY` is absent
  or empty. Implements `MarketDataProvider`.
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/simulator.py` owns
  `class SimulatorProvider(MarketDataProvider)`; must not perform HTTP calls.
  `docs/specs/market-data.md` §2 lists the required behaviours.
- Interfaces: `class SimulatorProvider(MarketDataProvider)` implementing
  `start`, `stop`, `add_ticker`, `remove_ticker`, driving GBM updates and writing
  quotes into the shared `PriceCache` via its `update(...)` method.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache.update`).
- Consumed by: `finally/backend/app/market/poller.py` (`run_market_task`), `finally/backend/tests/test_market.py`.
- Acceptance:
  - Generates prices with **Geometric Brownian Motion (GBM)** using per-ticker
    configurable drift and volatility; the sign of the step is random and the
    next price is always strictly positive.
  - Updates at roughly a **500ms** interval by default when started as an
    in-process background task (no external dependencies, no network).
  - Produces **correlated moves across tickers** (spec §2, e.g. tech names move
    together) and occasional random **"events"** that cause sudden **2–5%**
    moves on a ticker.
  - Seeds from realistic starting prices for the ten default tickers
    (`AAPL ~$190`, `GOOGL ~$175`, `MSFT`, `AMZN`, `TSLA`, `NVDA`, `META`, `JPM`,
    `V`, `NFLX`) — matching the default watchlist in `SPEC.md` acceptance 1.
  - `start()` runs until `stop()` is called; `add_ticker()` / `remove_ticker()`
    update the simulated universe without errors.
  - No HTTP/Massive client code in this file.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/simulator.py)`

### fin-aru: finally/backend/app/market/massive_client.py
- Scope: Optional Massive REST API poller implementing the same
  `MarketDataProvider` interface; selected when `MASSIVE_API_KEY` is set and
  non-empty.
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/massive_client.py` owns
  `class MassiveProvider(MarketDataProvider)`; must not contain GBM math.
  `docs/specs/market-data.md` §3 defines the polling/parsing contract.
- Interfaces: `class MassiveProvider(MarketDataProvider)` with `start`, `stop`,
  `add_ticker`, `remove_ticker`, an injectable HTTP/session dependency for tests,
  and response parsing into the same quote shape written through
  `PriceCache.update`. Poll interval configurable; free tier default 15 seconds.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache.update`).
- Consumed by: `finally/backend/app/market/poller.py` (`run_market_task`), `finally/backend/tests/test_market.py`.
- Acceptance:
  - Uses **REST polling (not WebSocket)** so it works across all tiers.
  - Polls for the **union of all watched tickers** on a configurable interval:
    free tier **15 seconds**, paid tiers **2–15 seconds**; the interval is
    settable via config/constructor.
  - Parses Massive REST responses into the **same quote format** as the
    simulator (latest price + previous price/change/change%/direction/timestamp)
    and writes them through `PriceCache.update`.
  - Malformed/empty API responses are handled without raising uncaught errors
    in the polling loop, leaving the cache unchanged or with valid numeric
    values only.
  - No GBM math in this file.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/massive_client.py)`

### fin-8ez: finally/backend/app/market/cache.py
- Scope: Single in-memory `PriceCache` shared by every consumer (SSE, portfolio
  valuation, trade execution, LLM context).
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/cache.py` owns `class PriceCache` (`update`, `get`,
  `all`); must not define provider logic. `docs/specs/market-data.md` §4 lists
  the cached fields.
- Interfaces: `class PriceCache` with `update(ticker, price, ...)`, `get(ticker)`
  and `all()`, holding latest price, previous price, change, change percent,
  direction (`up`, `down`, `flat`) and timestamp per ticker.
- Depends on: `<none>` (pure in-memory store; no provider imports).
- Consumed by: `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/stream.py`, `finally/backend/app/market/poller.py`, `finally/backend/tests/test_market.py`.
- Acceptance:
  - `update(ticker, price, ...)` stores latest price, previous price, absolute
    change, change percent, `direction` in `{"up", "down", "flat"}` and a
    timestamp; calling `update` again shifts the previous price forward and
    recomputes `direction`.
  - `get(ticker)` returns the latest quote for a ticker (and `None`/missing-safe
    behaviour for an unknown ticker), and `all()` returns quotes for every
    tracked ticker.
  - `direction` is `"flat"` when the price is unchanged, `"up"` when it
    increased, `"down"` when it decreased.
  - Cache performs no network or provider work (no imports from
    `simulator.py` / `massive_client.py`).
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/cache.py)`

### fin-yxs: finally/backend/app/market/stream.py
- Scope: SSE event generation for `GET /api/stream/prices`. Provides the async
  event stream; routing registration lives elsewhere (`api` phase).
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/stream.py` owns
  `def price_event_stream(cache) -> AsyncIterator[str]`; must not define routes.
  Endpoint contract in `SPEC.md` canonical API table and
  `docs/specs/market-data.md` §5.
- Interfaces: `def price_event_stream(cache) -> AsyncIterator[str]` yielding
  Server-Sent-Event frames from a `PriceCache`, pushing updates at roughly
  500ms–1s cadence. Each payload JSON includes `ticker`, `price`,
  `previous_price`, `change`, `change_percent`, `timestamp`, `direction`.
- Depends on: `finally/backend/app/market/cache.py` (`PriceCache.all`/`get`).
- Consumed by: `finally/backend/app/api` route `GET /api/stream/prices` (later phase), `finally/backend/tests/test_market.py`.
- Acceptance:
  - Yields **both named events** (`event: price\ndata: {...}`) **and standard
    unnamed `data: {...}` frames**, per the Event Dispatch Compatibility Rule in
    `docs/specs/market-data.md` §5, so `EventSource.onmessage` and
    `addEventListener("price", ...)` both receive ticks.
  - Each JSON payload includes `ticker`, `price`, `previous_price`, `change`,
    `change_percent`, `timestamp`, `direction` (`"up"` / `"down"` / `"flat"`).
  - Pushes price updates for all tracked/watched tickers at ~500ms–1s cadence
    for a long-lived connection.
  - Frames are well formed (`event: price`, `data: <json>` separated by blank
    lines) and valid JSON parses back to the expected keys.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/stream.py)`

### fin-b08: finally/backend/app/market/poller.py
- Scope: Background market task that drives the selected provider into the cache,
  plus the 30s portfolio snapshot loop helper.
- Architecture: `architecture.md` "Module / bead ownership" —
  `finally/backend/app/market/poller.py` owns
  `async def run_market_task(provider, cache)`, the 30s snapshot loop helper;
  must not define routes. `architecture.md` entrypoint wiring step 4: start the
  background market task and the 30s snapshot task on app startup.
- Interfaces: `async def run_market_task(provider, cache)` wiring a
  `MarketDataProvider` to a `PriceCache` until cancellation; a 30s snapshot loop
  helper (`async def run_snapshot_task(record_snapshot, repo, cache, interval=30)`)
  that calls the snapshot recorder every 30 seconds.
- Depends on: `finally/backend/app/market/base.py` (`MarketDataProvider`), `finally/backend/app/market/cache.py` (`PriceCache`).
- Consumed by: `finally/backend/app/main.py` startup hook (later phase), `finally/backend/tests/test_market.py`.
- Acceptance:
  - `run_market_task(provider, cache)` starts the provider, routes generated /
    polled prices into the shared `PriceCache` while running, and cleanly stops
    the provider when the task is cancelled (no leaked background tasks).
  - Works identically with `SimulatorProvider` and `MassiveProvider` because it
    only depends on the `MarketDataProvider` interface
    (`docs/specs/market-data.md` §1: both implementations are interchangeable).
  - Provides the 30-second snapshot loop helper per
    `docs/specs/database-and-portfolio.md` (snapshots every 30s; the post-trade
    snapshot is owned by the portfolio phase).
  - Defines no FastAPI routes.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/poller.py)`

### fin-w47: finally/backend/app/market/__init__.py
- Scope: Package marker for `finally/backend/app/market/` and convenient exports of
  the market package's public symbols.
- Architecture: `architecture.md` delivery layout lists
  `finally/backend/app/market/__init__.py` as a required phase file; the package
  supplies `MarketDataProvider`, `PriceCache`, `SimulatorProvider`,
  `MassiveProvider`, `price_event_stream` and `run_market_task` to later phases
  via lazy imports from `finally/backend/app/main.py`.
- Interfaces: package marker for `app.market`; re-exports (or lazy-imports)
  `MarketDataProvider`, `PriceCache`, `SimulatorProvider`, `MassiveProvider`,
  `price_event_stream`, `run_market_task`.
- Depends on: `finally/backend/app/market/base.py`, `finally/backend/app/market/cache.py`, `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/stream.py`, `finally/backend/app/market/poller.py`.
- Consumed by: `finally/backend/app/main.py` (later phase startup hook, lazy imports), `finally/backend/tests/test_market.py`.
- Acceptance:
  - `import app.market` succeeds.
  - The package exports the market symbols used by later phases
    (`MarketDataProvider`, `PriceCache`, `SimulatorProvider`, `MassiveProvider`,
    `price_event_stream`, `run_market_task`) without importing DB/portfolio
    modules.
  - No provider behavior is implemented in this file.
- Verify: `(cd finally/backend && uv run python -m compileall -q app/market/__init__.py)`

### fin-82v: finally/backend/tests/test_market.py
- Scope: Backend unit tests proving GBM output, Massive response parsing, and
  provider interface conformance, plus cache/SSE behaviour owned by this phase.
- Architecture: `architecture.md` "Unit tests" —
  `finally/backend/tests/test_market.py`: GBM output, Massive response parsing,
  interface conformance. `docs/specs/testing-and-e2e.md`:
  "Market data (`test_market.py`): simulator GBM prices, Massive REST parsing,
  shared interface conformance."
- Interfaces: pytest module importing `app.market.base`, `app.market.cache`,
  `app.market.simulator`, `app.market.massive_client`, `app.market.stream`,
  `app.market.poller`.
- Depends on: `finally/backend/app/market/base.py`, `finally/backend/app/market/cache.py`, `finally/backend/app/market/simulator.py`, `finally/backend/app/market/massive_client.py`, `finally/backend/app/market/stream.py`, `finally/backend/app/market/poller.py`, `finally/backend/app/market/__init__.py`.
- Consumed by: `<none>` (verification entry point for this phase).
- Acceptance:
  - **Interface conformance**: `MarketDataProvider` is abstract and both
    `SimulatorProvider` and `MassiveProvider` are subclasses exposing `start`,
    `stop`, `add_ticker`, `remove_ticker`.
  - **GBM output**: simulator produces positive prices that change over
    successive updates; seeded prices start near the realistic defaults; price
    change direction/percent is reported; sudden event moves of 2–5% are
    possible; correlation/volatility configuration is exercised.
  - **Massive response parsing**: representative REST payloads (single quote and
    multi-ticker) parse into the simulator quote shape (price, previous price,
    change, change percent, direction, timestamp) and are written to the cache;
    malformed/empty payloads are handled without crashing.
  - **PriceCache**: `update` records latest/previous/change/change_percent/
    direction/timestamp; `get` and `all` return the stored quotes; `direction`
    is `up`/`down`/`flat` as appropriate.
  - **SSE stream**: `price_event_stream(cache)` yields both `event: price` frames
    and unnamed `data:` frames whose JSON contains `ticker`, `price`,
    `previous_price`, `change`, `change_percent`, `timestamp`, `direction`.
  - **Poller**: `run_market_task(provider, cache)` populates the cache from a
    provider and stops cleanly on cancellation.
  - No trivial always-pass tests (`assert True` / import-only bodies). Tests run
    offline (no real Massive or network calls; HTTP is injected/faked).
- Verify: `(cd finally/backend && uv run pytest tests/test_market.py -q)`

### fin-lkc: finally/backend/uv.lock
- Scope: Lockfile produced by `uv sync` for the backend `uv` project; consumed by
  the Dockerfile delivered in `project-foundation-support` and part of the
  phase-3 required-file gate.
- Architecture: `architecture.md` delivery phases (`core-market-infrastructure`)
  lists `finally/backend/uv.lock` in `required_files`; SPEC notes
  "`uv sync` ... generates `finally/backend/uv.lock` as a tool output; the
  lockfile remains owned by `core-market-infrastructure` as a required_file gate".
- Interfaces: uv lockfile at `finally/backend/uv.lock` (generated, not hand-written).
- Depends on: `finally/backend/pyproject.toml` (delivered in `project-foundation`).
- Consumed by: `finally/Dockerfile` (COPY build input, delivered in `project-foundation-support`), phase QA gate.
- Acceptance:
  - `finally/backend/uv.lock` exists and is a valid uv lockfile consistent with
    `finally/backend/pyproject.toml` (produced by running `uv sync` /
    `uv lock` in `finally/backend`).
  - It is not a stub or hand-written placeholder.
  - The full phase verification command passes:
    `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`
- Verify: `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`

## Phase context

Active delivery phase `core-market-infrastructure` only. Later phases start
automatically after QA `all_passed`.

- Phase verification: `test -f finally/backend/app/market/__init__.py && test -f finally/backend/app/market/base.py && test -f finally/backend/app/market/simulator.py && test -f finally/backend/app/market/massive_client.py && test -f finally/backend/app/market/cache.py && test -f finally/backend/app/market/stream.py && test -f finally/backend/app/market/poller.py && test -f finally/backend/tests/test_market.py && test -f finally/backend/uv.lock && (cd finally/backend && uv run pytest tests/test_market.py -q)`

## Future considerations

- Route registration for `GET /api/stream/prices` and provider selection in
  `create_app` (`MASSIVE_API_KEY` empty → simulator, non-empty → Massive) are
  wired by `finally/backend/app/main.py` in the later phase named in
  `architecture.md` (entrypoint wiring steps 3–4). Not in this phase's
  `required_files`.
- The 30s snapshot loop consumes the portfolio snapshot recorder, which is owned
  by `database-portfolio-engine`; `poller.py` only exposes the helper here.
