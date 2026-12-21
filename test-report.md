# Test Review — project-foundation

## Summary
Phase verify PASSED (exit 0), but the planned test file is far below plan: only one test exists.

## Evidence
- `TEST_PLAN.md` (24378 bytes) defines 7 in-scope requirement rows for phase `project-foundation`, all mapped to `finally/backend/tests/test_health.py`.
- `finally/backend/tests/test_health.py` (10 lines, 267 bytes) contains ONE test:
  - line 9: `assert resp.status_code == 200`
  - line 10: `assert resp.json() == {"status": "ok"}`
- Phase verify (`... && (cd finally/backend && uv run pytest tests/test_health.py -q) && ... npm run build`): exit 0, "1 passed", Next.js build succeeded.

## Per-requirement results

### R1 — `GET /api/health` -> 200 `{"status":"ok"}` and route registered via APIRouter (integration) — PARTIAL
- Test file: finally/backend/tests/test_health.py
- Covered: status 200 + decoded JSON equality (lines 9-10).
- MISSING: assertion that `/api/health` route paths contain the path, that route comes from the APIRouter in `finally/backend/app/api/__init__.py` (not declared inline in `main.py`), and `isinstance(create_app(), FastAPI)`.

### R2 — `GET /` serves static export from FRONTEND_OUT_DIR; 503 diagnostic when missing (integration) — FAIL
- Test file: finally/backend/tests/test_health.py
- MISSING entirely. No test sets `FRONTEND_OUT_DIR` to a tmp dir, no 200-with-fixture-content assertion, no 503-with-non-empty-body assertion, no placeholder-text negative assertion.
- (A stray unplanned file `finally/backend/app/test_main.py` contains partial root tests, but it is NOT the planned path and NOT executed by the phase verify command `pytest tests/test_health.py -q`.)

### R3 — next.config.js `output: 'export'`, page.tsx renders FinAlly / $10,000 / status, layout title (unit) — FAIL
- Test file: finally/backend/tests/test_health.py
- MISSING entirely: no file-content assertions on `finally/frontend/next.config.js`, `finally/frontend/app/page.tsx`, or `finally/frontend/app/layout.tsx`; no placeholder/"coming soon"/"lorem ipsum" negative checks.

### R4 — No auth, no CORS (`Access-Control-Allow-Origin` absent; no CORSMiddleware registered) (integration) — FAIL
- Test file: finally/backend/tests/test_health.py
- MISSING entirely: no unauthenticated-request assertions, no header check, no `create_app().user_middleware` CORS check.

### R5 — `create_app()` + module-level `app = create_app()` usable as ASGI (integration) — FAIL (in planned path)
- Test file: finally/backend/tests/test_health.py
- The verify command's `uv run python -c "import app.main"` passes, but `tests/test_health.py` itself makes no assertion on `app.main.app` being a `FastAPI` instance, on `TestClient(app.main.app)` serving `/api/health`, or on route non-duplication. `app/test_main.py::test_module_level_app_exists` is unplanned and unexecuted by the gate.

### R6 — Lazy imports: `import app.main` must not pull in `app.db`, `app.market`, `app.portfolio`, `app.llm`; no API-key env required (unit) — FAIL
- Test file: finally/backend/tests/test_health.py
- MISSING entirely: no `sys.modules` / subprocess lazy-import assertion and no env-unset import check.

## Overall assessment
FAIL. Phase verify is green (build + single pytest green), but the TEST_PLAN.md is essentially unimplemented: 5 of 7 in-scope rows have no coverage at all in the planned test file and the remaining 2 are partial. This is a missing/weak test repair, not a plan defect — TEST_PLAN.md is coherent and sufficiently specific.

Repair owner: reopen closed bead `fin-lbx` (Implement finally/backend/tests/test_health.py per architecture) and add the missing tests to `finally/backend/tests/test_health.py`.

Out-of-scope future phases (project-foundation-support, core-market-infrastructure, database-portfolio-engine, watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release): DEFERRED — not evaluated and not required.
