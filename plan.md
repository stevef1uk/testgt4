# Implementation plan: project-foundation

Scope: the 10 required paths of the active phase `project-foundation` only. Later-phase files (`finally/backend/app/api/schemas.py`, `finally/backend/app/db/*`, `finally/backend/app/market/*`, and so on) are deferred to their owning phases.

Phase dependencies: `project-foundation` has `depends_on: []`. No active-phase file imports a later-phase module.

## Bead map

Ordering: unresolved beads first (in progress, then open), then the closed and already-green beads. `Depends on:` lists only edges between active-phase files.

### fin-ykj: finally/backend/app/main.py
- Scope: `create_app(...) -> FastAPI` plus module-level `app = create_app()` so `uvicorn app.main:app` resolves.
- Architecture: entrypoint wiring steps 1, 5 and 6 (environment config, router registration, static export mount). Steps 2 to 4 are deferred.
- Interfaces: `GET /api/health` returns `{"status": "ok"}`. `GET /` serves `index.html` from `FRONTEND_OUT_DIR` or `parents[2] / "frontend" / "out"`. When `index.html` is missing, `GET /` returns HTTP 503 with a diagnostic body naming the missing path. It never returns a placeholder page.
- Depends on: `<none>` (stdlib and FastAPI only).
- Consumed by: `finally/backend/tests/test_health.py`.
- Acceptance:
  - `uv run python -c "import app.main"` succeeds.
  - `GET /api/health` returns HTTP 200 with `{"status": "ok"}`.
  - With `FRONTEND_OUT_DIR` pointing at a temp directory containing `index.html` (body `<html>FinAlly</html>`), `GET /` returns HTTP 200 and the response body equals the file contents.
  - With `FRONTEND_OUT_DIR` pointing at a temp directory with no `index.html`, `GET /` returns HTTP 503 and the body is a diagnostic that names the missing `index.html` path. The body is not an HTML placeholder page.
  - The module imports no `app.db` or `app.market` code.
- Verify: `cd finally/backend && uv sync && uv run python -c "import app.main"`

### fin-64y: finally/backend/app/api/__init__.py
- Scope: package marker for `finally/backend/app/api/`. It owns no route symbols in this phase.
- Architecture: planned backend API package layout.
- Interfaces: none.
- Depends on: `<none>`.
- Consumed by: `finally/backend/app/main.py` (package import only).
- Acceptance:
  - `import app.api` succeeds.
  - The file does not import `schemas.py` or any later-phase module.
- Verify: `cd finally/backend && uv run python -c "import app.api"`

### fin-3nd: finally/frontend/next.config.js
- Scope: Next.js config with `output: 'export'`, so `npm run build` writes a static export to `finally/frontend/out`.
- Architecture: overview (static export served by FastAPI).
- Interfaces: default export of the config object.
- Depends on: `finally/frontend/package.json` (fin-2dq).
- Consumed by: the `npm run build` gate.
- Acceptance:
  - `output` is `'export'`.
  - `npm run build` succeeds and produces `finally/frontend/out/index.html`.
- Verify: `cd finally/frontend && npm install --ignore-scripts && npm run build`

### fin-brs: finally/frontend/app/layout.tsx
- Scope: root App Router layout that imports `./globals.css` and renders `children` in `<html>` and `<body>`.
- Architecture: frontend section, project-foundation skeleton.
- Interfaces: default export `RootLayout({ children })`.
- Depends on: `finally/frontend/app/globals.css` (fin-air), `finally/frontend/tsconfig.json` (fin-0k0).
- Consumed by: `finally/frontend/app/page.tsx`.
- Acceptance:
  - Imports `./globals.css`.
  - Document title is `FinAlly`.
  - `npm run build` succeeds.
- Verify: `cd finally/frontend && npm run build`

### fin-ev2: finally/frontend/app/page.tsx
- Scope: skeleton home page with a `FinAlly` heading. Application-polish replaces it later.
- Architecture: shared-file note (skeleton only in project-foundation).
- Interfaces: default export `Page()`.
- Depends on: `finally/frontend/app/layout.tsx` (fin-brs).
- Consumed by: none in this phase.
- Acceptance:
  - Renders a `FinAlly` heading.
  - Imports no component from `finally/frontend/components/`.
  - `npm run build` succeeds.
- Verify: `cd finally/frontend && npm run build`

### fin-air: finally/frontend/app/globals.css
- Scope: plain CSS base styles. Tailwind is deferred to application-polish.
- Architecture: project-foundation creates plain CSS.
- Interfaces: none.
- Depends on: `<none>`.
- Consumed by: `finally/frontend/app/layout.tsx`.
- Acceptance: valid CSS; no Tailwind or `polish.css` dependency.
- Verify: `cd finally/frontend && npm run build`

### fin-2dq: finally/frontend/package.json
- Scope: Next.js, React and React DOM dependencies with `build` and `dev` scripts.
- Architecture: frontend section; Dockerfile stage 1 runs `npm install --ignore-scripts && npm run build`.
- Interfaces: npm scripts `build` and `dev`.
- Depends on: `<none>`.
- Consumed by: `finally/frontend/next.config.js`, `finally/frontend/tsconfig.json`.
- Acceptance: contains `next`, `react` and `react-dom`; `npm install --ignore-scripts` succeeds.
- Verify: `cd finally/frontend && npm install --ignore-scripts`

### fin-0k0: finally/frontend/tsconfig.json
- Scope: TypeScript config for the Next.js App Router.
- Architecture: frontend section.
- Interfaces: none.
- Depends on: `finally/frontend/package.json` (fin-2dq).
- Consumed by: `finally/frontend/app/layout.tsx`, `finally/frontend/app/page.tsx`.
- Acceptance: valid JSON; `npm run build` type-checks the app directory.
- Verify: `cd finally/frontend && npm run build`

### fin-ahu: finally/backend/pyproject.toml
- Scope: uv project with FastAPI and uvicorn dependencies and the `app` package.
- Architecture: backend files; uv-managed backend.
- Interfaces: project metadata and dependencies.
- Depends on: `<none>`.
- Consumed by: `finally/backend/uv.lock`, `finally/backend/app/main.py`.
- Acceptance: `uv sync` succeeds and generates `finally/backend/uv.lock`.
- Verify: `cd finally/backend && uv sync`

### fin-lbx: finally/backend/tests/test_health.py
- Scope: pytest module covering `GET /api/health` and the `GET /` static-serving contract.
- Architecture: unit tests, `test_health.py`.
- Interfaces: test functions only.
- Depends on: `finally/backend/app/main.py` (fin-ykj).
- Consumed by: the phase gate `uv run pytest tests/test_health.py -q`.
- Status: bead fin-lbx is closed and the file exists on disk. Per planning rules, coverage is satisfied by the closed bead. It is not reopened or duplicated here. If the `GET /` assertions below are missing from the file, the sync reopens this bead.
- Acceptance:
  - Uses `app.main.create_app` or `app.main.app` with a test client.
  - Asserts `GET /api/health` returns status 200 and body `{"status": "ok"}`.
  - Asserts `GET /` returns status 200 and the file contents when `index.html` exists in the configured `FRONTEND_OUT_DIR`.
  - Asserts `GET /` returns status 503 with a diagnostic naming the missing `index.html` when the export directory has no `index.html`.
  - Imports no database or market module.
- Verify: `cd finally/backend && uv run pytest tests/test_health.py -q`

## Phase gate

`test -f finally/backend/pyproject.toml && test -f finally/backend/app/main.py && test -f finally/backend/app/api/__init__.py && test -f finally/backend/tests/test_health.py && test -f finally/frontend/package.json && test -f finally/frontend/tsconfig.json && test -f finally/frontend/next.config.js && test -f finally/frontend/app/layout.tsx && test -f finally/frontend/app/page.tsx && test -f finally/frontend/app/globals.css && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`

## Future considerations

- `finally/backend/app/api/schemas.py` (`HealthResponse`) belongs to database-portfolio-engine. The health route here returns a plain dict.
- Router registration in `finally/backend/app/api/__init__.py` is added when routers exist in later phases.
