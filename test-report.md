# Test Review — Project Foundation (recheck of prior finding)

## Summary
All in-scope (`project-foundation`) tests present and substantive; phase verify exit=0.
14 passed in tests/test_health.py; frontend `npm run build` succeeded.

## Per-requirement results
### R1 — health route via APIRouter — PASS
- Test file: finally/backend/tests/test_health.py (test_create_app_is_fastapi_and_registers_health_router, test_health_returns_ok)
- Verify result: passed
- Notes: asserts FastAPI instance, `/api/health` in app routes, router module defines route, 200 + `{"status":"ok"}`.
- Evidence: finally/backend/tests/test_health.py:31 assert isinstance(app, FastAPI) / :37 assert "/api/health" in api_paths / :42 assert resp.json() == {"status": "ok"}

### R2 — GET / serves export or 503 diagnostic — PASS
- Test file: finally/backend/tests/test_health.py (test_root_serves_index_html, test_root_returns_503_when_index_missing)
- Verify result: passed
- Notes: uses tmp_path FRONTEND_OUT_DIR fixtures; asserts 200 with fixture content, 503 with non-empty diagnostic, no placeholder/coming-soon text.
- Evidence: finally/backend/tests/test_health.py:50 assert "fin-ally-fixture-content" in resp.text / :60 assert resp.status_code == 503

### R3 — frontend static-export/page contract — PASS
- Test file: finally/backend/tests/test_health.py (test_next_config_declares_static_export, test_page_tsx_contract, test_layout_tsx_metadata_title)
- Verify result: passed
- Notes: reads committed source; asserts output:'export', FinAlly/10,000/connection marker, no placeholder/lorem/coming-soon, layout title.
- Evidence: finally/backend/tests/test_health.py:70 assert ("output: 'export'" in content) or ('output: "export"' in content) / :76 assert "FinAlly" in content / :77 assert "10,000" in content / :79 assert "connecting" in content.lower() or "connection" in content.lower()

### R4 — no auth / no CORS — PASS
- Test file: finally/backend/tests/test_health.py (test_health_requires_no_credentials, test_root_requires_no_credentials, test_no_cors_headers_or_middleware)
- Verify result: passed
- Notes: /api/health 200 and / 200-or-503 with no credentials; no access-control-allow-origin on /api/health and / (both canonical /api/* probes) with Origin header; user_middleware has no CORS.
- Evidence: finally/backend/tests/test_health.py:117 assert "access-control-allow-origin" not in {...} / :124 assert "cors" not in str(mw).lower()

### R5 — module-level app — PASS
- Test file: finally/backend/tests/test_health.py (test_module_level_app_exists, test_health_route_registered_exactly_once)
- Verify result: passed
- Notes: asserts app attribute is FastAPI, TestClient serves health, route registered exactly once in module app and fresh create_app().
- Evidence: finally/backend/tests/test_health.py:132 assert hasattr(main_module, "app") / :133 assert isinstance(main_module.app, FastAPI) / :145 assert paths.count("/api/health") == 1

### R6 — lazy imports / no env vars — PASS
- Test file: finally/backend/tests/test_health.py (test_import_main_is_lazy, test_import_main_without_optional_env_vars)
- Verify result: passed
- Notes: fresh subprocess asserts none of app.db/app.db.connection/app.market/app.market.stream/app.portfolio/app.llm in sys.modules after importing app.main; import succeeds with MASSIVE_API_KEY/OPENROUTER_API_KEY/LLM_MOCK unset and create_app() returns FastAPI.
- Evidence: finally/backend/tests/test_health.py:157 "assert not bad, bad\n" / :180 "assert isinstance(a, FastAPI)\n"

## Prior finding disposition
- The unplanned `finally/backend/app/test_main.py` no longer exists (checked `ls finally/backend/app/` → `api`, `db`, `main.py`, `__pycache__`); its coverage was folded into `finally/backend/tests/test_health.py` per the finding.
- Future phases (project-foundation-support, core-market-infrastructure, database-portfolio-engine, watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release) are deferred and not evaluated.

## Overall assessment
All project-foundation requirements have substantive, real assertions; phase verify exit=0. PASS.
