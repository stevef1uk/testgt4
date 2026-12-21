# Test Review — Project Foundation (project-foundation)

## Summary
All in-scope tests pass; phase verify passed (EXIT:0, 14 passed in tests/test_health.py, Next.js static export build succeeded).

## Scope
- In-scope: `project-foundation` (6 TEST_PLAN.md requirement rows, all mapped to `finally/backend/tests/test_health.py`, bead `fin-lbx`, closed).
- Deferred (not audited, not required in this phase): `project-foundation-support`, `core-market-infrastructure`, `database-portfolio-engine`, `watchlist-market-ui`, `portfolio-visualisation-trading`, `ai-trading-assistant`, `application-polish`, `testing-release`.

## Per-requirement results

### project-foundation — GET /api/health returns 200 {"status":"ok"} via APIRouter — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_create_app_is_fastapi_and_registers_health_router`, `test_health_returns_ok`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":39,"excerpt":"    assert resp.json() == {\"status\": \"ok\"}"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":32,"excerpt":"    assert \"/api/health\" in api_paths"}
- Notes: Asserts `isinstance(create_app(), FastAPI)`, `/api/health` in app paths and in `app.api.router.routes` (proves router registration, not inline), `resp.status_code == 200` and decoded JSON equals `{"status": "ok"}`. Real assertions.

### project-foundation — GET / serves index.html from FRONTEND_OUT_DIR, 503 diagnostic when missing — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_root_serves_index_html`, `test_root_returns_503_when_index_missing`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":49,"excerpt":"    assert resp.status_code == 200"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":60,"excerpt":"    assert resp.status_code == 503"}
- Notes: Uses tmp_path + monkeypatch FRONTEND_OUT_DIR so it is independent of build order; asserts 200 with fixture content, 503 with non-empty diagnostic body, and absence of placeholder/"coming soon" text.

### project-foundation — next.config.js output:'export' + page.tsx shell (FinAlly, $10,000, status) — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_next_config_declares_static_export`, `test_page_tsx_contract`, `test_layout_tsx_metadata_title`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":70,"excerpt":"    assert (\"output: 'export'\" in content) or ('output: \"export\"' in content)"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":76,"excerpt":"    assert \"FinAlly\" in content"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":77,"excerpt":"    assert \"10,000\" in content"}
- Notes: Reads committed source, asserts `output: 'export'`, `FinAlly`, `10,000`, connection marker, metadata title, and no placeholder/lorem text.

### project-foundation — single-user, no auth, no CORS — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_health_requires_no_credentials`, `test_root_requires_no_credentials`, `test_no_cors_headers_or_middleware`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":117,"excerpt":"        assert \"access-control-allow-origin\" not in {"}
- Notes: Asserts 200 for /api/health with no credentials, 200/503 (never 401/403) for /, absence of `access-control-allow-origin` when an Origin header is sent, and no CORS entry in `app.user_middleware`.

### project-foundation — main.py exposes create_app() and module-level app — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_module_level_app_exists`, `test_health_route_registered_exactly_once`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":137,"excerpt":"    assert resp.json() == {\"status\": \"ok\"}"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":145,"excerpt":"        assert paths.count(\"/api/health\") == 1"}
- Notes: Asserts module attribute `app` is a FastAPI instance usable via TestClient, and `/api/health` route count == 1 on both module-level app and fresh create_app().

### project-foundation — import app.main succeeds lazily with only phase-1 modules — PASS
- Test file: finally/backend/tests/test_health.py
- Tests: `test_import_main_is_lazy`, `test_import_main_without_optional_env_vars`
- Evidence: {"file":"finally/backend/tests/test_health.py","line":169,"excerpt":"    assert result.returncode == 0, result.stderr"}
- Evidence: {"file":"finally/backend/tests/test_health.py","line":192,"excerpt":"    assert result.returncode == 0, result.stderr"}
- Notes: Subprocess asserts none of `app.db`, `app.db.connection`, `app.market`, `app.market.stream`, `app.portfolio`, `app.llm` in sys.modules after import, with MASSIVE_API_KEY/OPENROUTER_API_KEY/LLM_MOCK unset; `create_app()` returns FastAPI.

## Phase verify
Command: cd fin/mayor/rig && test -f ... && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)
Result: EXIT:0 — 14 passed, 1 warning; Next.js build succeeded (static export generated).

## Overall assessment
PASS. All in-scope project-foundation requirements have real, substantive test coverage in finally/backend/tests/test_health.py (real content assertions, no stubs/TODOs/assert True), and the phase verify command exits green. Future phases are deferred. No test files from future phases demanded. Ready for QA sign-off.
