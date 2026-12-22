# Implementation plan — project-foundation

Active phase: project-foundation. Only the 10 paths in required_files are in scope. Later phases get their own beads.

## Bead map (execution order: unresolved work first)

### fin-la1: finally/frontend/next.config.js
- Scope: Next.js config with `output: 'export'` so `npm run build` writes finally/frontend/out/index.html.
- Architecture: frontend static-export setup in architecture.md, project-foundation section.
- Interfaces: default export of the Next config object; `output` set to `'export'`.
- Depends on: <none>
- Consumed by: finally/frontend/app/page.tsx, finally/frontend/app/layout.tsx
- Acceptance: config sets output to 'export'; no server-only options; build gate `npm run build` succeeds in finally/frontend.
- Verify: cd finally/frontend && npm run build

### fin-rw1: finally/frontend/app/page.tsx
- Scope: skeleton home page rendering the FinAlly heading. No later-phase component imports.
- Architecture: project-foundation skeleton page in architecture.md.
- Interfaces: default export page component rendering a heading element with text FinAlly.
- Depends on: finally/frontend/app/layout.tsx, finally/frontend/next.config.js
- Consumed by: finally/frontend/out/index.html (static export)
- Acceptance: built export HTML contains the text FinAlly inside a heading element; no imports of components from later phases.
- Verify: cd finally/frontend && npm run build && grep -q FinAlly out/index.html

### fin-3h5: finally/frontend/app/layout.tsx
- Scope: root layout wrapping children, importing globals.css.
- Architecture: project-foundation root layout in architecture.md.
- Interfaces: default export layout component taking children.
- Depends on: finally/frontend/app/globals.css
- Consumed by: finally/frontend/app/page.tsx
- Acceptance: layout renders children; imports app/globals.css; builds under npm run build.
- Verify: cd finally/frontend && npm run build

### fin-air: finally/frontend/app/globals.css
- Scope: minimal global stylesheet for the skeleton.
- Architecture: project-foundation styles in architecture.md.
- Interfaces: none (stylesheet).
- Depends on: <none>
- Consumed by: finally/frontend/app/layout.tsx
- Acceptance: file exists with valid CSS; no later-phase polish rules.
- Verify: test -f finally/frontend/app/globals.css

### fin-2dq: finally/frontend/package.json
- Scope: Next.js and React dependencies and build/dev scripts.
- Architecture: frontend package manifest in architecture.md.
- Interfaces: scripts `build` and `dev`; dependencies next, react, react-dom.
- Depends on: <none>
- Consumed by: finally/frontend/tsconfig.json, finally/frontend/next.config.js
- Acceptance: npm install --ignore-scripts succeeds; `npm run build` script defined.
- Verify: cd finally/frontend && npm install --ignore-scripts && npm run build

### fin-0k0: finally/frontend/tsconfig.json
- Scope: TypeScript config for the Next.js app.
- Architecture: frontend TypeScript config in architecture.md.
- Interfaces: none (config).
- Depends on: finally/frontend/package.json
- Consumed by: finally/frontend/app/layout.tsx, finally/frontend/app/page.tsx
- Acceptance: file is valid JSON; compiler accepts the app/ directory.
- Verify: cd finally/frontend && npm run build

### fin-ahu: finally/backend/pyproject.toml
- Scope: uv project metadata for FastAPI backend.
- Architecture: backend project file in architecture.md.
- Interfaces: package `app`; dependency fastapi; pytest in dev group.
- Depends on: <none>
- Consumed by: finally/backend/app/main.py, finally/backend/tests/test_health.py
- Acceptance: `uv sync` succeeds in finally/backend.
- Verify: cd finally/backend && uv sync

### fin-912: finally/backend/app/api/__init__.py
- Scope: package marker for API routes in this phase.
- Architecture: backend API package in architecture.md.
- Interfaces: empty package init (no routes beyond health in this phase).
- Depends on: <none>
- Consumed by: finally/backend/app/main.py
- Acceptance: module imports cleanly under uv run python -c "import app.main".
- Verify: cd finally/backend && uv run python -c "import app.api"

### fin-m7b: finally/backend/app/main.py
- Scope: create_app factory; GET /api/health returns {"status": "ok"}; GET / serves finally/frontend/out/index.html or returns 503 with a diagnostic naming index.html.
- Architecture: create_app and static-serving section in architecture.md.
- Interfaces: create_app() -> FastAPI; route GET /api/health; route GET / (static index or 503).
- Depends on: finally/backend/app/api/__init__.py, finally/backend/pyproject.toml
- Consumed by: finally/backend/tests/test_health.py
- Acceptance: importing app.main imports no app.db or app.market module; 503 body is not an HTML placeholder.
- Verify: cd finally/backend && uv run python -c "import app.main"

### fin-lbx: finally/backend/tests/test_health.py
- Scope: unit tests for health route, static index serving, 503 diagnostic, and no app.db/app.market import in app.main.
- Architecture: test_health.py in architecture.md, project-foundation test section.
- Interfaces: uses create_app from app.main; sets FRONTEND_OUT_DIR per test.
- Depends on: finally/backend/app/main.py
- Consumed by: none
- Acceptance: GET /api/health returns 200 and {"status": "ok"}; GET / returns 200 with exact index.html bytes when present; returns 503 naming index.html when missing.
- Verify: cd finally/backend && uv run pytest tests/test_health.py -q
- Note: bead is closed; the file exists on disk. Keep this bead as the owner. Do not reopen unless the file is missing or stubbed.

## Future considerations
- Later phases add routes, DB, and market modules with their own beads. None are in scope here.
