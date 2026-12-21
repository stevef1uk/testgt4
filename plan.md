# Implementation plan

## Phase

Active delivery phase: **project-foundation** (Project Foundation) — runnable skeleton only:
a `uv`-managed FastAPI project that imports cleanly, exposes `GET /api/health` returning
`{"status": "ok"}`, serves the Next.js static export (`output: 'export'`) at `GET /` from
`finally/frontend/out/index.html`, and returns 503 with a diagnostic body when the export is
missing (never a placeholder page). Every file below is owned by this phase only; later phases
extend `page.tsx`, `layout.tsx`, `globals.css` and `main.py` with components, real DB wiring
and market data, and must not be pre-built here.

## Bead map

Queue order is topological over the `Depends on:` edges (every prerequisite precedes its
consumer) and puts remaining work first. `fin-ahu` is already in progress; then the backend
core (`fin-ahu` pyproject -> `fin-f6e` api package), then the frontend scaffold
(`fin-2dq` package.json -> `fin-0k0` tsconfig -> `fin-vk6` next.config -> `fin-air` globals ->
`fin-brs` layout -> `fin-ev2` page), then `fin-ykj` main entrypoint (which consumes the frontend
export), then `fin-lbx` health test suite (which consumes the app). The shared phase gate
(`qa_verify_command`) covers all ten beads, so a bead can only close once every earlier bead in
this order is green.

### fin-ahu: finally/backend/pyproject.toml
- Scope: `uv` project manifest for the FastAPI backend (project name, `requires-python >= 3.11`, dependencies `fastapi`, `uvicorn[standard]`, `pytest`, `httpx` for tests, and any thin deps needed to import `app.main`). No application logic.
- Architecture: "Planned file layout" backend list; "Module / bead ownership" (`finally/backend/app/main.py` provides `def create_app(...) -> FastAPI`); launch command `uvicorn app.main:app --host 0.0.0.0 --port 8010`.
- Interfaces: provides the environment for `import app.main` (package `app` discoverable from `finally/backend`); no exported Python symbols.
- Depends on: <none>
- Consumed by: finally/backend/app/api/__init__.py (fin-f6e), finally/backend/app/main.py (fin-ykj), finally/backend/tests/test_health.py (fin-lbx)
- Acceptance:
  - `finally/backend/pyproject.toml` exists and declares a PEP 621 project with a Python version that supports FastAPI (`requires-python` >= 3.11) and the FastAPI/Uvicorn dependencies (fastapi, uvicorn) plus pytest for the test suite.
  - `cd finally/backend && uv sync` succeeds from a clean checkout and creates `.venv`.
  - The project layout allows `uv run python -c "import app.main"` once `finally/backend/app/main.py` exists (package `app` at `finally/backend/app/`).
- Verify: `test -f finally/backend/pyproject.toml && (cd finally/backend && uv sync)`

### fin-f6e: finally/backend/app/api/__init__.py
- Scope: API router package for this phase. Defines a FastAPI `APIRouter` serving exactly one route, `GET /api/health`, which returns `{"status": "ok"}`. SPEC.md and architecture.md do not fix the router variable's name and do not define any `include_router(s)` helper; the polecat names the router and `finally/backend/app/main.py` imports that same router object from this package and registers it on the app inside `create_app` (architecture entrypoint wiring step 5: "Register routers from `finally/backend/app/api/__init__.py`"). Do not invent helper functions beyond what the router needs, and do not define portfolio/watchlist/chat routers here (later phases add them and this file is extended then).
- Architecture: "HTTP + entrypoint integration" table row `GET | /api/health | Read-only health check (for Docker/deployment)`; "Requirements / project-foundation": `GET /api/health` returning `{"status": "ok"}`; entrypoint wiring step 5 "Register routers from `finally/backend/app/api/__init__.py`"; SPEC "Canonical API endpoints" row `GET | /api/health | Read-only health check (for Docker/deployment)`.
- Interfaces: one module-level `fastapi.APIRouter` instance exposing route `GET /api/health` with response body `{"status": "ok"}`. No other exported symbol names are mandated by SPEC.md or architecture.md.
- Depends on: finally/backend/pyproject.toml (fin-ahu)
- Consumed by: finally/backend/app/main.py (fin-ykj), finally/backend/tests/test_health.py (fin-lbx)
- Acceptance:
  - `GET /api/health` responds `200` with JSON body exactly `{"status": "ok"}` (no extra keys, no placeholder text).
  - The health route is registered on the FastAPI app built by `create_app` by importing the router defined in `finally/backend/app/api/__init__.py` and calling `app.include_router(...)` from `finally/backend/app/main.py` (the route is not declared inline in `finally/backend/app/main.py`).
  - Module contains no portfolio, watchlist, chat, market or DB logic.
- Verify: `test -f finally/backend/app/api/__init__.py && (cd finally/backend && uv run python -c "import app.api")`

### fin-2dq: finally/frontend/package.json
- Scope: Next.js/React/TypeScript manifest for the frontend with the `next` / `react` / `react-dom` dependencies and `dev` / `build` / `start` scripts; the `build` script must produce a static export.
- Architecture: "Planned file layout" frontend list; "Docker & Deployment" Stage 1 (`npm install --ignore-scripts`, then `npm run build` writing `finally/frontend/out`); "Requirements / project-foundation": Next.js static export (`output: 'export'`).
- Interfaces: npm scripts `build` (`next build`) and `dev`; dependencies resolved by later component beads.
- Depends on: <none>
- Consumed by: finally/frontend/tsconfig.json (fin-0k0), finally/frontend/next.config.js (fin-vk6), finally/frontend/app/layout.tsx (fin-brs), finally/frontend/app/page.tsx (fin-ev2)
- Acceptance:
  - `finally/frontend/package.json` declares `next`, `react` and `react-dom` in `dependencies` and a `build` script invoking `next build`.
  - `cd finally/frontend && npm install --ignore-scripts` succeeds from a clean checkout.
  - No test/lint scripts that would fail this phase's gate; the package set is only what the static-export build needs.
- Verify: `test -f finally/frontend/package.json && (cd finally/frontend && npm install --ignore-scripts)`

### fin-0k0: finally/frontend/tsconfig.json
- Scope: TypeScript configuration for the Next.js app router source (`app/`), strict mode, `jsx: "preserve"`, Next-provided `plugins`/`include` settings and `paths` for the app root.
- Architecture: "Planned file layout" frontend list; "Docker & Deployment" Stage 1 copies `tsconfig.json` into the builder image before `npm run build`.
- Interfaces: compiler options consumed by `next build`.
- Depends on: finally/frontend/package.json (fin-2dq)
- Consumed by: finally/frontend/app/layout.tsx (fin-brs), finally/frontend/app/page.tsx (fin-ev2)
- Acceptance:
  - `finally/frontend/tsconfig.json` is valid JSON extending Next.js defaults (`"jsx": "preserve"`, `"strict": true`, `"moduleResolution": "bundler"`, `"plugins": [{"name": "next"}]`, `"include"` covering `app` and `.next/types`).
  - `cd finally/frontend && npm run build` type-checks the phase-1 app files without errors.
- Verify: `test -f finally/frontend/tsconfig.json && (cd finally/frontend && npm run build)`

### fin-vk6: finally/frontend/next.config.js
- Scope: Next.js config enabling the static export: `output: 'export'`, so `npm run build` writes `finally/frontend/out/`.
- Architecture: "Overview" (`output: 'export'`); "Requirements / project-foundation": Next.js static export (`output: 'export'`) in `finally/frontend/`; "Docker & Deployment" Stage 1 (`finally/frontend/out` is the artifact copied to the runtime stage).
- Interfaces: `output: 'export'` config consumed by `next build`; produces `finally/frontend/out/index.html`.
- Depends on: finally/frontend/package.json (fin-2dq)
- Consumed by: finally/frontend/app/page.tsx (fin-ev2), finally/backend/app/main.py (fin-ykj — serves `finally/frontend/out/index.html`)
- Acceptance:
  - `finally/frontend/next.config.js` sets `output: 'export'`.
  - `cd finally/frontend && npm run build` writes `finally/frontend/out/index.html`.
- Verify: `test -f finally/frontend/next.config.js && (cd finally/frontend && npm run build) && test -f finally/frontend/out/index.html`

### fin-air: finally/frontend/app/globals.css
- Scope: Base global stylesheet loaded by `layout.tsx` (reset/box-sizing, dark-themed base colors, typography). Later phases add component-level polish (`polish.css`); nothing from later phases here.
- Architecture: "Planned file layout" frontend list; "Docker & Deployment" Stage 1 copies `finally/frontend/app` into the builder image.
- Interfaces: CSS file imported by `finally/frontend/app/layout.tsx`; no JS exports.
- Depends on: <none>
- Consumed by: finally/frontend/app/layout.tsx (fin-brs), finally/frontend/app/page.tsx (fin-ev2)
- Acceptance:
  - `finally/frontend/app/globals.css` exists and contains non-empty base rules (reset/box-sizing plus base body styling); no placeholder comment-only file.
  - The stylesheet is imported by `layout.tsx` and included in the static export build (`npm run build` succeeds).
- Verify: `test -f finally/frontend/app/globals.css && (cd finally/frontend && npm run build)`

### fin-brs: finally/frontend/app/layout.tsx
- Scope: App-router root layout for phase 1: html/body shell, metadata title containing `FinAlly`, imports `globals.css`, renders `{children}`. Phase 1 has no core components yet — the layout must not import component modules that later phases create.
- Architecture: "Planned file layout" frontend list; "Requirements / project-foundation" (`GET /` serves the exported dashboard); "Module / bead ownership" (component files are later phases).
- Interfaces: default-exported `RootLayout({ children })` React component; exports `metadata`.
- Depends on: finally/frontend/tsconfig.json (fin-0k0), finally/frontend/app/globals.css (fin-air)
- Consumed by: finally/frontend/app/page.tsx (fin-ev2)
- Acceptance:
  - `finally/frontend/app/layout.tsx` default-exports a root layout that renders `<html lang="en">` and `<body>{children}</body>` and imports `./globals.css`.
  - Metadata title contains `FinAlly`.
  - `npm run build` compiles the layout with the app router and emits `finally/frontend/out/index.html`.
- Verify: `test -f finally/frontend/app/layout.tsx && (cd finally/frontend && npm run build)`

### fin-ev2: finally/frontend/app/page.tsx
- Scope: Phase-1 dashboard entry page. Default-exports a page component that renders a real, minimal static-exportable dashboard shell: the `FinAlly` heading, the seeded `$10,000` cash figure and the stream connection indicator. It must not import later-phase component modules (Header/Watchlist/etc.) — those are added in `application-polish`. The static export `finally/frontend/out/index.html` produced by this page is what `GET /` serves.
- Architecture: "Overview" (`GET /` must serve the real exported dashboard and never a placeholder page); "Requirements / project-foundation"; "Planned file layout" (`finally/frontend/app/page.tsx`, extended later by `application-polish` to mount the eight core components).
- Interfaces: default-exported `Home` page component; renders server-side-safe JSX so `output: 'export'` produces `finally/frontend/out/index.html` containing the `FinAlly` heading and `$10,000`.
- Depends on: finally/frontend/app/layout.tsx (fin-brs), finally/frontend/app/globals.css (fin-air), finally/frontend/next.config.js (fin-vk6), finally/frontend/package.json (fin-2dq)
- Consumed by: finally/backend/app/main.py (fin-ykj — serves `finally/frontend/out/index.html` at `GET /`)
- Acceptance:
  - `finally/frontend/app/page.tsx` default-exports a React page component that renders a `FinAlly` heading, `$10,000` cash, and a stream/connection status indicator — no "placeholder"/"coming soon" text.
  - `cd finally/frontend && npm run build` produces `finally/frontend/out/index.html` whose content includes `FinAlly` (real exported dashboard, not a stub).
  - No imports from `finally/frontend/components/*` (those files do not exist in this phase).
- Verify: `test -f finally/frontend/app/page.tsx && (cd finally/frontend && npm run build) && test -f finally/frontend/out/index.html`

### fin-ykj: finally/backend/app/main.py
- Scope: FastAPI application factory for phase 1. `def create_app(...) -> FastAPI` builds the app, imports the router exported by `finally/backend/app/api/__init__.py` and registers it with `app.include_router(...)` (architecture entrypoint wiring step 5 — the router's variable name is whatever `finally/backend/app/api/__init__.py` defines, not a name invented in SPEC/architecture), and mounts the frontend static export. Reads `FRONTEND_OUT_DIR` from the environment, defaulting to `finally/frontend/out` relative to the repo root (`Path(__file__).resolve().parents[2] / "frontend" / "out"`). `GET /` serves `index.html` from that directory with `200`, or returns status `503` with a diagnostic body when `index.html` is missing — never a placeholder dashboard. Exports a module-level `app = create_app()` so `uvicorn app.main:app --host 0.0.0.0 --port 8010` works. DB init, market providers and background tasks belong to later phases: keep those imports inside the factory (lazy) so `import app.main` succeeds using only phase-1 modules.
- Architecture: "HTTP + entrypoint integration" (entrypoint wiring `def create_app(...) -> FastAPI`: config from env `MASSIVE_API_KEY`, `LLM_MOCK`, `OPENROUTER_API_KEY`, `FRONTEND_OUT_DIR`; step 5 register routers from `finally/backend/app/api/__init__.py`; step 6 mount static export from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"` and `GET /` returns 503 diagnostic if `index.html` is missing); server launch command `uvicorn app.main:app --host 0.0.0.0 --port 8010`; "Requirements / project-foundation".
- Interfaces: `def create_app(...) -> FastAPI`; module-level `app = create_app()`; root route `GET /` (200 static `index.html` or 503 diagnostic); `GET /api/health` registered via the `APIRouter` imported from `finally/backend/app/api/__init__.py`.
- Depends on: finally/backend/pyproject.toml (fin-ahu), finally/backend/app/api/__init__.py (fin-f6e), finally/frontend/app/page.tsx (fin-ev2), finally/frontend/next.config.js (fin-vk6), finally/frontend/package.json (fin-2dq — for the static export consumed by the root route)
- Consumed by: finally/backend/tests/test_health.py (fin-lbx)
- Acceptance:
  - `create_app()` returns a `FastAPI` instance; module-level `app` exists so `uvicorn app.main:app --host 0.0.0.0 --port 8010` is a valid launch command.
  - `GET /api/health` returns `{"status": "ok"}` on the created app.
  - `GET /` serves the built static export `index.html` when `FRONTEND_OUT_DIR` (or the default `finally/frontend/out`) contains it, and returns HTTP `503` with a diagnostic body when it does not; a placeholder HTML page is never returned.
  - No CORS middleware (same-origin) and no auth.
  - `cd finally/backend && uv run python -c "import app.main"` succeeds with only phase-1 modules present.
- Verify: `(cd finally/backend && uv run python -c "import app.main")`

### fin-lbx: finally/backend/tests/test_health.py
- Scope: pytest suite proving the phase-1 health contract and the module import contract.
- Architecture: "Unit tests" — `finally/backend/tests/test_health.py`: lazy init, tables, seed data, `/api/health`; "Requirements / project-foundation"; "Integration and testing" (backend tests run via `uv run pytest`).
- Interfaces: uses `app.main.create_app` (fin-ykj) and the FastAPI `TestClient`; no exported symbols.
- Depends on: finally/backend/app/main.py (fin-ykj), finally/backend/app/api/__init__.py (fin-f6e)
- Consumed by: <none>
- Acceptance:
  - Test `GET /api/health` through the app from `create_app(...)` using `fastapi.testclient.TestClient`: status code `200` and JSON body exactly `{"status": "ok"}`.
  - Test that `create_app(...)` returns a `fastapi.FastAPI` instance and that the `/api/health` route is registered on it.
  - Test the root-route contract when the static export is absent: `GET /` returns status `503` with a diagnostic body (not `200` and not an HTML placeholder page).
  - No trivial always-pass tests: every test asserts the response status/body or app state; no `assert True`, no import-only tests.
- Verify: `(cd finally/backend && uv run pytest tests/test_health.py -q)`

## Notes on phase boundaries

- `finally/backend/app/db/schema.sql`, `finally/backend/app/db/seed.py`, `finally/frontend/next-env.d.ts`,
  `finally/Dockerfile`, `finally/docker-compose.yml`, `finally/.env.example` and the start/stop scripts
  belong to the next phase (`project-foundation-support`) and get their own beads there.
  `main.py` must therefore import any DB/market modules lazily so phase 1's
  `uv run python -c "import app.main"` passes without them.
- `finally/frontend/out/` is a build artifact of `npm run build`; it is never committed
  (`finally/.gitignore` is a later phase) but must be produced by the phase gate.

## Phase verification (shared gate — every bead's close requires it green)

`test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

## Future considerations

- DB init, market providers, background tasks and the `FRONTEND_OUT_DIR` runtime mount are
  wired in later phases; this phase keeps the entrypoint import-clean and serves the export
  with the documented 503 fallback.
