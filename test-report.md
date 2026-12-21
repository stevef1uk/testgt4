# Test Review — Project Foundation

## Summary
All in-scope tests pass; phase verify passed (14 passed, Next.js static export build succeeded).

## Scope
In-scope phase: `project-foundation`. Out-of-scope/future phases (`project-foundation-support, core-market-infrastructure, database-portfolio-engine, watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release`) are deferred — their tests/bead IDs are not evaluated in this phase.

## Per-requirement results
### project-foundation / health route via APIRouter — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_create_app_is_fastapi_and_registers_health_router, test_health_returns_ok)
- Notes: asserts isinstance(create_app(), FastAPI), "/api/health" in app routes and in app.api.router routes, 200 + {"status": "ok"}.

### project-foundation / GET / static export or 503 diagnostic — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_root_serves_index_html, test_root_returns_503_when_index_missing)
- Notes: uses tmp_path FRONTEND_OUT_DIR so independent of build order; asserts 200 with fixture content and 503 non-empty diagnostic; no placeholder/"coming soon" text.

### project-foundation / frontend static-export + shell contract — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_next_config_declares_static_export, test_page_tsx_contract, test_layout_tsx_metadata_title)
- Notes: asserts output: 'export' in next.config.js; FinAlly, 10,000 and connection-status marker in page.tsx; title contains FinAlly; no placeholder/lorem text.

### project-foundation / no auth and no CORS — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_health_requires_no_credentials, test_root_requires_no_credentials, test_no_cors_headers_or_middleware)
- Notes: /api/health and / succeed without credentials (never 401/403); no access-control-allow-origin header even with Origin sent; no CORS middleware registered.

### project-foundation / create_app + module-level app export — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_module_level_app_exists, test_health_route_registered_exactly_once)
- Notes: app.main.app is a FastAPI instance serving /api/health 200; /api/health registered exactly once on both module app and fresh create_app().

### project-foundation / lazy imports, importable with only phase-1 modules — PASS
- Test file: finally/backend/tests/test_health.py
- Verify result: passed (test_import_main_is_lazy, test_import_main_without_optional_env_vars)
- Notes: subprocess asserts none of app.db/app.db.connection/app.market/app.market.stream/app.portfolio/app.llm in sys.modules after import app.main, with optional env vars unset; create_app() returns FastAPI.

## Verify command
`cd fin/mayor/rig && test -f ... && (cd finally/backend && uv sync && uv run python -c "import app.main") && (cd finally/backend && uv run pytest tests/test_health.py -q) && (cd finally/frontend && npm install --ignore-scripts) && (cd finally/frontend && npm run build)`
Result: exit 0 — 14 passed, 1 warning; Next.js build compiled and generated static pages (4/4).

## Overall assessment
PASS. Every in-scope `project-foundation` requirement row has an existing test file with real, substantive assertions (no stubs/TODOs/`assert True`), and the phase verify command is green. Future-phase rows are deferred until their delivery phases. No plan gaps or SPEC contract mismatches found.
