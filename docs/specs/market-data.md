# FinAlly — Market Data & SSE Streaming Specification

This document specifies the market data providers, shared price cache, and SSE streaming contract for **FinAlly**. It is linked from [SPEC.md](../../SPEC.md).

## 1. Two Implementations, One Interface

Both the simulator (`finally/backend/app/market/simulator.py`) and the Massive client (`finally/backend/app/market/massive_client.py`) implement the same abstract base class in `finally/backend/app/market/base.py`. The backend selects which implementation to run based on `MASSIVE_API_KEY`. All downstream components (price cache, SSE streaming, portfolio valuation, LLM context, frontend) are agnostic to the data source.

## 2. Built-in Simulator (Default)

Used when `MASSIVE_API_KEY` is absent or empty:

- Generates prices using **Geometric Brownian Motion (GBM)** with configurable drift and volatility per ticker.
- Updates at **~500ms** intervals.
- Correlated moves across tickers (e.g., tech stocks move together).
- Occasional random "events" — sudden 2–5% moves on a ticker for realism/drama.
- Starts from realistic seed prices (e.g., AAPL ~$190, GOOGL ~$175, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX).
- Runs as an in-process background task (`finally/backend/app/market/poller.py`) with no external dependencies.

## 3. Massive API Client (Optional)

Used when `MASSIVE_API_KEY` is set and non-empty:

- REST API polling (not WebSocket) — works across all tiers.
- Polls for the union of all watched tickers on a configurable interval:
  - Free tier (5 calls/min): poll every 15 seconds.
  - Paid tiers: poll every 2–15 seconds depending on tier.
- Parses REST responses into the same quote format as the simulator.

## 4. Shared Price Cache (`finally/backend/app/market/cache.py`)

- A single background task (simulator or Massive poller) writes to an in-memory `PriceCache`.
- Holds latest price, previous price, change, change percent, direction (`up`, `down`, `flat`), and timestamp for each ticker.
- SSE streams, portfolio valuation, trade execution, and LLM context all read from this cache.

## 5. SSE Streaming (`finally/backend/app/market/stream.py`)

- **Endpoint**: `GET /api/stream/prices`
- Long-lived SSE connection consumed by the frontend via native `EventSource`.
- Pushes price updates for all tracked/watched tickers at ~500ms–1s cadence.
- Each event payload includes: `ticker`, `price`, `previous_price`, `change`, `change_percent`, `timestamp`, and `direction` (`"up"`, `"down"`, or `"flat"`).
- **Event Dispatch Compatibility Rule**: W3C `EventSource` specifies that named events (`event: price\ndata: ...`) only trigger listeners attached via `addEventListener("price", handler)`, whereas `source.onmessage` only fires for unnamed messages or `event: message`. To prevent silent event loss:
  - The server SSE stream should yield both named events (`event: price`) and standard unnamed `data: {...}` frames.
  - The frontend client MUST register listeners for both `addEventListener("price", ...)` and `onmessage` so price ticks update smoothly and trigger flash animations without latency.
- Client handles reconnection automatically via `EventSource` built-in retry and reflects connection state in the header status indicator (green = connected, yellow = reconnecting, red = disconnected).
