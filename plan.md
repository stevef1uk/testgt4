# Implementation plan: project-foundation

Active phase: `project-foundation` (Project Foundation). Scope is the 10 `required_files` for this phase only. Later-phase files (routes, db, market, llm, Dockerfile, schema) are out of scope here.

Bead IDs below come from `bd list --status=open --flat --limit=0 in this session. No beads were created or deleted during this rework.

## Execution order

Unresolved work first, with dependency edges respected: `fin-la1` (open), then `fin-3h5` (layout, in progress), then `fin-rw1` (page, open), since `fin-rw1` depends on `fin-3h5`. The remaining beads are verified on disk and follow.

1. `fin-la1` — `finally/frontend/next.config.js` (open)
2. `fin-3h5` — `finally/frontend/app/layout.tsx` (in progress; prerequisite of `fin-rw1`)
3. `fin-rw1` — `finally/frontend/app/page.tsx` (open; depends on `fin-3h5`)
4. Remaining beads (`fin-ahu`, `fin-912`, `fin-m7b`, `fin-lbx`, `fin-air`, `fin-2dq`, `fin-0k0`) are verified on disk and follow.

## Bead map

### fin-la1: finally/frontend/next.config.js
- Scope: Next.js config with `output: 'export'` so `npm run build` writes a static export to `finally/frontend/out/`.
- Architecture: static export is required so FastAPI serves `finally/frontend/out/index.html` at `GET /`.
- Interfaces: CommonJS module exporting the Next config object with `output: 'export'`.
- Depends on: `finally/frontend/package.json` (fin-2dq) for the Next.js dependency.
- Consumed by: `finally/frontend/app/page.tsx` build; `finally/backend/app/main.py` (reads the `out/` directory via `FRONTEND_OUT_DIR`).
- Acceptance:
  - `output` is exactly `'export'`.
  - `npm run build` produces `finally/frontend/out/index.html`.
- Verify: `(cd finally/frontend && npm run build) && test -f finally/frontend/out/index.html`

### fin-3h5: finally/frontend/app/layout.tsx
- Scope: root App Router layout: `<html>`/`<body>`, imports `./globals.css`, sets page title `FinAlly`.
- Architecture: required file of project-foundation.
- Interfaces: default export `RootLayout({children})`.
- Depends on: `finally/frontend/app/globals.css` (fin-air), `finally/frontend/package.json` (fin-2dq), `finally/frontend/tsconfig.json` (fin-0k0).
- Consumed by: `finally/frontend/app/page.tsx` (fin-rw1).
- Acceptance:
  - Imports `./globals.css`.
  - Renders `children` inside `<body>`.
  - Build passes.
- Verify: `(cd finally/frontend && npm run build)`

### fin-rw1: finally/frontend/app/page.tsx
- Scope: Next.js skeleton home page. Renders a root `<main>` with the `FinAlly` heading. Later phase (`application-polish`) replaces it to mount all eleven UI modules; do not mount component modules here.
- Architecture: `finally/frontend/app/page.tsx` is a required file of project-foundation (see architecture.md Requirements, shared-file note).
- Interfaces: default export `Home` page component, no props.
- Depends on: `finally/frontend/app/layout.tsx` (fin-3h5), which must be implemented first.
- Consumed by: `finally/frontend/next.config.js` build output (static export); `finally/Dockerfile` in project-foundation-support (COPY of frontend directory).
- Acceptance:
  - Renders without runtime error under `next build`.
  - Contains the `FinAlly` heading text.
  - Imports nothing from later-phase components.
- Verify: `(cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

### fin-ahu: finally/backend/pyproject.toml
- Scope: uv project metadata. Declares `fastapi` and `uvicorn` as runtime dependencies. `pytest` and `httpx` as dev dependencies.
- Architecture: `finally/backend/pyproject.toml` is required; `uv sync` generates `finally/backend/uv.lock`.
- Interfaces: `[project]` name `finally-backend`, `requires-python >= 3.12`.
- Depends on: none.
- Consumed by: `finally/backend/app/main.py` (imports fastapi), `finally/backend/tests/test_health.py` (uses httpx TestClient).
- Acceptance:
  - `uv sync` succeeds.
  - Declares fastapi, uvicorn, pytest, httpx.
- Verify: `(cd finally/backend && uv sync && uv run python -c "import app.main")`

### fin-912: finally/backend/app/api/__init__.py
- Scope: defines `router` (`APIRouter`) with `GET /api/health` returning `{"status": "ok"}`.
- Architecture: in project-foundation this file must NOT import `app.api.routes_stream` or any later-phase module.
- Interfaces: `router: APIRouter`; `health() -> dict` at `GET /api/health`.
- Depends on: none (fastapi only).
- Consumed by: `finally/backend/app/main.py` (includes `router`).
- Acceptance:
  - `GET /api/health` returns HTTP 200 with JSON `{"status": "ok"}`.
  - File contains no `routes_stream` import.
- Verify: `(cd finally/backend && uv run pytest tests/test_health.py -q)`

### fin-m7b: finally/backend/app/main.py
- Scope: `create_app(...) -> FastAPI` and module-level `app = create_app()`. Includes `router` from `app.api`. Mounts the static export from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"`.
- Architecture: `GET /` serves `index.html` when present; returns HTTP 503 with a diagnostic body when missing (never a placeholder page).
- Interfaces: `def create_app(...) -> FastAPI`; `app: FastAPI`.
- Depends on: `finally/backend/app/api/__init__.py` (fin-912), `finally/backend/pyproject.toml` (fin-ahu).
- Consumed by: `finally/backend/tests/test_health.py` (imports `app.main`); the Dockerfile ENTRYPOINT `app.main:app`.
- Acceptance:
  - Imports no `app.db` or `app.market` module in this phase.
  - `GET /` returns 503 with a diagnostic body when `index.html` is missing.
  - `GET /` serves the export when `index.html` exists.
- Verify: `(cd finally/backend && uv run python -c "import app.main")`

### fin-lbx: finally/backend/tests/test_health.py
- Scope: pytest tests with `fastapi.testclient.TestClient` against `app.main.app`.
- Architecture: test file listed in `required_files`; covers `/api/health` and the `GET /` 503 diagnostic.
- Interfaces: test functions `test_health_ok`, `test_root_503_without_export`.
- Depends on: `finally/backend/app/main.py` (fin-m7b), `finally/backend/app/api/__init__.py` (fin-912).
- Consumed by: phase gate `uv run pytest tests/test_health.py -q`.
- Acceptance:
  - `test_health_ok` asserts status 200 and body `{"status": "ok"}`.
  - `test_root_503_without_export` asserts status 503 when the export directory is absent.
- Verify: `(cd finally/backend && uv run pytest tests/test_health.py -q)`

### fin-air: finally/frontend/app/globals.css
- Scope: plain global CSS for the skeleton (body background, font family). Tailwind is NOT imported here; application-polish adds it.
- Architecture: required file of project-foundation.
- Interfaces: none (global stylesheet).
- Depends on: none.
- Consumed by: `finally/frontend/app/layout.tsx` (fin-3h5).
- Acceptance:
  - File exists and is non-empty.
  - Contains no `@import "tailwindcss"`.
- Verify: `(cd finally/frontend && npm run build)`

### fin-2dq: finally/frontend/package.json
- Scope: Next.js and React dependencies, `build` script `next build`. Tailwind is declared in application-polish, not here.
- Architecture: required file of project-foundation.
- Interfaces: scripts `build`, `dev`, `start`.
- Depends on: none.
- Consumed by: `finally/frontend/next.config.js` (fin-la1), `finally/frontend/tsconfig.json` (fin-0k0), Dockerfile frontend-builder stage.
- Acceptance:
  - `npm install --ignore-scripts` succeeds.
  - `npm run build` succeeds.
- Verify: `(cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

### fin-0k0: finally/frontend/tsconfig.json
- Scope: TypeScript config for Next.js app router (`strict: true`, `jsx: preserve`, include `app/**`).
- Architecture: required file of project-foundation.
- Interfaces: compiler options only.
- Depends on: `finally/frontend/package.json` (fin-2dq).
- Consumed by: `finally/frontend/app/layout.tsx` (fin-3h5), `finally/frontend/app/page.tsx` (fin-rw1).
- Acceptance:
  - `npm run build` type-checks `app/layout.tsx` and `app/page.tsx` without errors.
- Verify: `(cd finally/frontend && npm run build)`

## Phase gate (full required_files verification)

`test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

## Future considerations

- Later phases own `finally/backend/app/db/*`, `finally/backend/app/market/*`, routes, and LLM modules. They are not planned here.
