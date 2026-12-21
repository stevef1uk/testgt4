# Implementation plan: project-foundation

Scope: this plan covers only the 10 required paths of the active phase `project-foundation` (Project Foundation). Later-phase files such as `finally/backend/app/api/schemas.py`, `finally/backend/app/db/*`, `finally/backend/app/market/*`, and all other components are deferred to their owning phases and are not planned here.

Phase dependencies: `project-foundation` has `depends_on: []`. No active-phase file imports a later-phase module. `finally/backend/app/main.py` imports no DB or market module in this phase.

## Bead map

Ordering: unresolved beads first (open, then in progress), then beads that are already closed and green. Depends on lists only edges between active-phase files.

### fin-ykj: finally/backend/app/main.py
- Scope: `def create_app(...) -> FastAPI` in `finally/backend/app/main.py`, plus module-level `app = create_app()` so `uvicorn app.main:app` resolves.
- Architecture: Entrypoint wiring steps 1, 5 and 6 (config from environment, register routers, mount static export). Steps 2 to 4 are deferred to later amendments and must not be imported here.
- Interfaces: `def create_app(...) -> FastAPI`; `app: FastAPI`. Exposes `GET /api/health` returning `{"status": "ok"}` and `GET /` serving `finally/frontend/out/index.html` from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"`.
- Depends on: `<none>` (imports stdlib and FastAPI only).
- Consumed by: `finally/backend/tests/test_health.py` (imports `app.main`).
- Acceptance:
  - Importing `app.main` succeeds under `uv run python -c "import app.main"`.
  - `GET /api/health` returns HTTP 200 with body `{"status": "ok"}`.
  - `GET /` returns the exported `index.html` when present and HTTP 503 with a diagnostic body (not a placeholder page) when the export is missing.
  - No import of `app.db` or `app.market` anywhere in the module.
- Verify: `cd finally/backend && uv sync && uv run python -c "import app.main"`

### fin-64y: finally/backend/app/api/__init__.py
- Scope: package marker for `finally/backend/app/api/`. Architecture assigns route registration to the entrypoint, so this file owns no route symbols in this phase.
- Architecture: Planned file layout (backend API package); Entrypoint wiring step 5 (register routers from this package in later phases).
- Interfaces: none. The package exports no `health_router` or other symbol in this phase. The `/api/health` route is defined in `finally/backend/app/main.py`.
- Depends on: `<none>`.
- Consumed by: `finally/backend/app/main.py` (package import only; no symbol is imported from it).
- Acceptance:
  - The file exists and is importable as `app.api`.
  - It does not import `HealthResponse`, `schemas.py`, or any module from a later phase.
  - `uv run python -c "import app.api"` succeeds once `finally/backend/app/main.py` exists.
- Verify: `cd finally/backend && uv run python -c "import app.api"`

### fin-3nd: finally/frontend/next.config.js
- Scope: Next.js config setting `output: 'export'` so `npm run build` writes a static export to `finally/frontend/out`.
- Architecture: Overview (static export served by FastAPI); project-foundation phase description.
- Interfaces: default export of the Next config object with `output: 'export'`.
- Depends on: `finally/frontend/package.json` (already green, fin-2dq).
- Consumed by: `finally/frontend/app/page.tsx` and the build gate `npm run build`.
- Acceptance:
  - `output` is set to `'export'`.
  - `npm run build` in `finally/frontend` succeeds with this file present.
- Verify: `cd finally/frontend && npm install --ignore-scripts && npm run build`

### fin-brs: finally/frontend/app/layout.tsx
- Scope: root App Router layout that imports `globals.css` and renders `children` in `<html>` and `<body>`.
- Architecture: Frontend section; project-foundation skeleton.
- Interfaces: default export `RootLayout({ children })`.
- Depends on: `finally/frontend/app/globals.css` (already green, fin-air); `finally/frontend/tsconfig.json` (already green, fin-0k0).
- Consumed by: `finally/frontend/app/page.tsx` (rendered within this layout by the App Router).
- Acceptance:
  - Imports `./globals.css`.
  - Sets document title to `FinAlly`.
  - `npm run build` succeeds.
- Verify: `cd finally/frontend && npm run build`

### fin-ev2: finally/frontend/app/page.tsx
- Scope: skeleton home page for this phase. Application-polish replaces it later with the composed page that mounts all eleven UI modules.
- Architecture: Shared-file note: skeleton only in project-foundation.
- Interfaces: default export `Page()` rendering the `FinAlly` heading.
- Depends on: `finally/frontend/app/layout.tsx` (fin-brs, open; must be implemented first).
- Consumed by: none in this phase.
- Acceptance:
  - Renders a `FinAlly` heading.
  - Does not import any component from `finally/frontend/components/` (those are later-phase files).
  - `npm run build` succeeds.
- Verify: `cd finally/frontend && npm run build`

### fin-air: finally/frontend/app/globals.css
- Scope: plain CSS base styles. Tailwind wiring is deferred to application-polish.
- Architecture: Frontend styling note (project-foundation creates plain CSS).
- Interfaces: none (stylesheet).
- Depends on: `<none>`.
- Consumed by: `finally/frontend/app/layout.tsx`.
- Acceptance:
  - File exists with valid CSS.
  - Does not require Tailwind or `polish.css`.
- Verify: `cd finally/frontend && npm run build`

### fin-2dq: finally/frontend/package.json
- Scope: Next.js and React dependencies with `build` and `dev` scripts. Tailwind is a later dev dependency.
- Architecture: Frontend section; Dockerfile stage 1 runs `npm install --ignore-scripts && npm run build`.
- Interfaces: npm scripts `build` and `dev`.
- Depends on: `<none>`.
- Consumed by: `finally/frontend/next.config.js`, `finally/frontend/tsconfig.json`.
- Acceptance:
  - Contains `next`, `react`, and `react-dom`.
  - `npm install --ignore-scripts` succeeds.
- Verify: `cd finally/frontend && npm install --ignore-scripts`

### fin-0k0: finally/frontend/tsconfig.json
- Scope: TypeScript config for the Next.js App Router.
- Architecture: Frontend section.
- Interfaces: none.
- Depends on: `finally/frontend/package.json`.
- Consumed by: `finally/frontend/app/layout.tsx`, `finally/frontend/app/page.tsx`.
- Acceptance: valid JSON; `npm run build` type-checks the app directory.
- Verify: `cd finally/frontend && npm run build`

### fin-ahu: finally/backend/pyproject.toml
- Scope: uv project with FastAPI and uvicorn dependencies and the `app` package.
- Architecture: Backend files; uv managed backend.
- Interfaces: project metadata and dependencies.
- Depends on: `<none>`.
- Consumed by: `finally/backend/uv.lock` (generated by `uv sync`), `finally/Dockerfile`, `finally/backend/app/main.py`.
- Acceptance: `uv sync` succeeds and generates `finally/backend/uv.lock`.
- Verify: `cd finally/backend && uv sync`

### fin-lbx: finally/backend/tests/test_health.py
- Scope: pytest module asserting `GET /api/health` returns HTTP 200 and `{"status": "ok"}`.
- Architecture: Unit tests, `test_health.py` (lazy init, tables, seed data, `/api/health`).
- Interfaces: test functions only.
- Depends on: `finally/backend/app/main.py` (fin-ykj, open).
- Consumed by: `uv run pytest tests/test_health.py -q` in the phase gate.
- Acceptance:
  - Uses `app.main.create_app` or `app.main.app` with a test client.
  - Asserts status 200 and body `{"status": "ok"}`.
  - Does not import any database or market module.
- Verify: `cd finally/backend && uv run pytest tests/test_health.py -q`

## Phase gate

`test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

## Future considerations

- `finally/backend/app/api/schemas.py` (`HealthResponse` and related models) belongs to `database-portfolio-engine`. The health route in this phase returns a plain dict.
- Route registration in `finally/backend/app/api/__init__.py` is added when routers exist in later phases.
