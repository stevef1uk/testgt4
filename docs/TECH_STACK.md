# FinAlly — Tech Stack, Architecture & Deployment

This document defines the technical architecture, repository layout, environment configuration, static serving contract, and Docker deployment model for **FinAlly**. It is linked from [SPEC.md](../SPEC.md).

## 1. Architecture Overview

### Single Container, Single Port

```text
┌─────────────────────────────────────────────────┐
│  Docker Container (port 8010)                   │
│                                                 │
│  FastAPI (Python/uv)                            │
│  ├── /api/*          REST endpoints             │
│  ├── /api/stream/*   SSE streaming              │
│  └── /*              Static file serving         │
│                      (Next.js export)            │
│                                                 │
│  SQLite database (volume-mounted)               │
│  Background task: market data polling/sim        │
└─────────────────────────────────────────────────┘
```

- **Frontend**: Next.js with TypeScript, built as a static export (`output: 'export'`), served by FastAPI as static files.
- **Backend**: FastAPI (Python), managed as a `uv` project.
- **Database**: SQLite, single file at `db/finally.db`, volume-mounted for persistence.
- **Real-time data**: Server-Sent Events (SSE) — one-way server→client push, universal browser support.
- **AI integration**: LiteLLM → OpenRouter (Cerebras for fast inference), with structured outputs for trade execution.
- **Market data**: Environment-variable driven — built-in GBM simulator by default, real data via Massive API if `MASSIVE_API_KEY` is provided.

### Architecture Decision Rationale

| Decision | Rationale |
|---|---|
| SSE over WebSockets | One-way push is all we need; simpler, no bidirectional complexity, universal browser support |
| Static Next.js export | Single origin, no CORS issues, one port, one container, simple deployment |
| SQLite over Postgres | No auth = no multi-user = no need for a database server; self-contained, zero config |
| Single Docker container | Single-command run; no docker-compose required for production |
| `uv` for Python | Fast, modern Python project management; reproducible lockfile |
| Market orders only | Eliminates order book, limit order logic, and partial fills — dramatically simpler portfolio math |

---

## 2. Directory Structure

```text
finally/
├── frontend/                 # Next.js TypeScript project (static export)
├── backend/                  # FastAPI uv project (Python)
│   └── app/db/               # Schema definitions, seed data, migration logic
├── planning/                 # Project-wide documentation for agents
│   ├── PLAN.md               # Project plan / runbook
│   └── ...                   # Additional agent reference docs
├── scripts/
│   ├── start_mac.sh          # Launch Docker container (macOS/Linux)
│   ├── stop_mac.sh           # Stop Docker container (macOS/Linux)
│   ├── start_windows.ps1     # Launch Docker container (Windows PowerShell)
│   └── stop_windows.ps1      # Stop Docker container (Windows PowerShell)
├── test/                     # Playwright E2E tests + docker-compose.test.yml
│   ├── e2e.spec.ts           # Root smoke & end-to-end user journeys
│   ├── specs/                # Test scenarios (*.spec.ts)
│   ├── pages/                # Page Objects (dashboard, watchlist, trade, portfolio, chat)
│   ├── fixtures/             # Shared Playwright fixtures
│   ├── api/                  # API test helpers
│   ├── docker-compose.test.yml
│   └── playwright.config.ts
├── db/                       # Volume mount target (SQLite file lives here at runtime)
│   └── .gitkeep              # Directory exists in repo; finally.db is gitignored
├── Dockerfile                # Multi-stage build (Node → Python)
├── docker-compose.yml        # Optional convenience wrapper
├── .env                      # Environment variables (created from .env.example)
├── .env.example              # Committed template for environment variables
└── .gitignore
```

### Key Boundaries

- **`finally/frontend/`** is a self-contained Next.js project. It knows nothing about Python and communicates exclusively via `/api/*` and `/api/stream/*` on the same origin.
- **`finally/backend/`** is a self-contained `uv` project with its own `pyproject.toml`. It owns database initialization, schema, seed data, API routes, SSE streaming, market data, and LLM integration.
- **`finally/backend/app/main.py`** is the application entry point and **must define `def create_app(...) -> FastAPI`** wiring all canonical routes from [api-contracts.md](specs/api-contracts.md), SSE, and static serving. `finally/backend/app/api/__init__.py` **must exist** and provide the API router / FastAPI factory.
- **`finally/backend/app/api/schemas.py`** defines the Pydantic request/response contracts for the canonical routes. Backend tests and Playwright E2E tests must match these contracts verbatim.
- **`finally/backend/app/db/`** contains schema SQL definitions and seed logic. The backend lazily initializes SQLite on startup/first request — creating tables and seeding the ten default tickers (`AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`) and `$10,000` cash balance if missing/empty.
- **`finally/.env`** contains runtime configuration seeded from `finally/.env.example`.
- **`finally/db/`** is the runtime volume mount target where `finally.db` persists across restarts.
- **`finally/test/`** contains Playwright E2E tests and `docker-compose.test.yml`. Unit tests live inside `finally/frontend/` and `finally/backend/`.
- **`finally/scripts/`** contains idempotent start/stop scripts wrapping Docker commands.

---

## 3. Static Serving Contract (Single Source of Truth)

The Next.js static export **must** be served by FastAPI on the same origin:

- `npm run build` with `output: "export"` produces a static export in `finally/frontend/out/` (Next.js default — do not set `distDir`).
- `finally/Dockerfile` **must** set `WORKDIR /app/backend` in Stage 2 (copying `backend/` into `/app/backend/`) and `COPY --from=frontend /frontend/out /app/frontend/out`, so the container layout mirrors the repository layout (`/app/backend/app/main.py`, `/app/frontend/out/`, `/app/db/`).
- `finally/backend/app/main.py` **must** resolve the static export root via `Path(os.environ["FRONTEND_OUT_DIR"])` if `FRONTEND_OUT_DIR` is set, otherwise `Path(__file__).resolve().parents[2] / "frontend" / "out"`. Because both local (`finally/backend/app/main.py`) and container (`/app/backend/app/main.py`) place `main.py` two directories below the project root, `parents[2] / "frontend" / "out" / "index.html"` resolves identically in both environments (`finally/frontend/out/index.html` locally and `/app/frontend/out/index.html` in Docker).
- **No hardcoded placeholder/fallback HTML page.** If the export file is missing, return an error (e.g. `503` with a diagnostic body) — **never** a hardcoded `<h1>Finally</h1>` placeholder.
- `GET /` must render the **actual dashboard**: the page title/heading (`FinAlly`), the ten default tickers with live prices, and the `$10,000` cash balance.

---

## 4. Environment Variables

```bash
# Required: OpenRouter API key for LLM chat functionality
OPENROUTER_API_KEY=your-openrouter-api-key-here

# Optional: Massive (Polygon.io) API key for real market data
# If not set, the built-in market simulator is used (recommended for most users)
MASSIVE_API_KEY=

# Optional: Set to "true" for deterministic mock LLM responses (testing)
LLM_MOCK=false
```

### Behavior & Precedence

- `MASSIVE_API_KEY` set and non-empty → backend uses Massive REST API for market data.
- `MASSIVE_API_KEY` absent or empty → backend uses the built-in market simulator.
- `LLM_MOCK=true` → backend returns deterministic mock LLM responses (for E2E tests and CI).
- Valid `OPENROUTER_API_KEY` provided and `LLM_MOCK` not explicitly `"true"` → live LLM mode enabled (`LLM_MOCK=false`).
- **Environment Precedence Rule**: Startup scripts (`scripts/start_mac.sh`) and processes MUST preserve any existing environment variables exported in the caller's shell (e.g. `export OPENROUTER_API_KEY=...`). Sourcing `.env` MUST NOT overwrite non-empty caller environment variables with placeholder defaults.

---

## 5. Docker & Deployment

### Multi-Stage Dockerfile (`finally/Dockerfile`)

```text
Stage 1: node:20-slim
  - Copy frontend/ (including package.json)
  - npm install && npm run build (produces static export at frontend/out/)

Stage 2: python:3.12-slim
  - Install uv
  - WORKDIR /app/backend
  - Copy backend/ (including uv.lock) into /app/backend/
  - uv sync (install Python dependencies from lockfile)
  - COPY --from=frontend /frontend/out /app/frontend/out
  - EXPOSE 8010
  - CMD: uvicorn app.main:app --host 0.0.0.0 --port 8010
```

The Docker build contract has two explicitly related stages:
1. **Stage 1 (Node build stage, `node:20-slim`)** installs frontend dependencies declared in `finally/frontend/package.json` and runs the production build producing the static export at `finally/frontend/out/`.
2. **Stage 2 (Python runtime stage, `python:3.12-slim`)** installs `uv`, sets `WORKDIR /app/backend`, copies the backend sources into `/app/backend/` and consumes the Stage 1 `finally/frontend/out/` artifact at `/app/frontend/out` (matching `parents[2] / "frontend" / "out"` from `/app/backend/app/main.py`), installs Python dependencies from `finally/backend/uv.lock` via `uv sync`, exposes port `8010`, and runs `uvicorn app.main:app --host 0.0.0.0 --port 8010`.

`architecture.md` MUST explicitly describe both stages, each base image, the concrete work in each stage, the `finally/frontend/out/` handoff between them, port `8010`, and the exact CMD/entrypoint.

### Docker Volume

SQLite persists via a named Docker volume:

```bash
docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally
```

`finally/db/` maps to `/app/db` in the container, where the backend writes `finally.db`.

### Start/Stop Scripts

- **`finally/scripts/start_mac.sh`** (macOS/Linux):
  - Preserves any pre-existing environment variables exported in the caller's shell (`OPENROUTER_API_KEY`, `LLM_MOCK`, `MASSIVE_API_KEY`) so `.env` never overrides real keys with placeholders.
  - Ensures `frontend/out/index.html` is built via `(cd frontend && npm run build)` if missing, builds the Docker image if needed, and launches the Docker container (`docker run -v finally-data:/app/db -p 8010:8010 --env-file .env finally`, forwarding any caller-overridden environment variables via `-e`).
  - Prints the URL (`http://localhost:8010`) and optionally opens the browser.
- **`finally/scripts/stop_mac.sh`** (macOS/Linux):
  - Stops and removes the running container.
  - Does **not** remove the `finally-data` volume (data persists).
- **`finally/scripts/start_windows.ps1`** / **`finally/scripts/stop_windows.ps1`**: PowerShell equivalents for Windows.
- All scripts must be idempotent (safe to run repeatedly).

### Optional Cloud Deployment

The single container is compatible with AWS App Runner, Render, or any container platform. Terraform configuration in `deploy/` is an optional stretch goal, not part of the core delivery.
