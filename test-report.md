# Test Review — Project Foundation Support

## Summary
Phase verify PASSED (exit 0; 9 pytest passed, frontend build succeeded, all required files present).
Coverage PARTIAL: only 1 of 8 active-phase (`project-foundation-support`) TEST_PLAN.md rows is implemented in tests.

## Per-requirement results

### project-foundation-support / R1 — schema.sql + seed.py (PASS)
- Test file: finally/backend/tests/test_schema.py
- Verify result: passed (9 passed in 0.01s)
- Notes: real assertions — six-table set from sqlite_master, PRAGMA table_info columns/defaults, idempotent re-execution, UNIQUE(user_id, ticker) IntegrityError on watchlist+positions, cross-user allowed, default seed row/cash 10000.0/exact ten tickers, seed idempotency. Reads schema.sql via stdlib sqlite3, imports app.db.seed only.

### project-foundation-support / R2 — finally/Dockerfile two-stage (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions exist for the Dockerfile (grep for "Dockerfile" in test_schema.py returns nothing). Planned checks: both stage bases, ordered instruction sequence, no CMD line, no `mkdir -p /app/db`, two FROM instructions, no later-phase COPY inputs.

### project-foundation-support / R3 — finally/docker-compose.yml (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions on compose content (dockerfile path, port 8010:8010, volume finally-data:/app/db, env_file .env, top-level named volume, no playwright/test service, no command: override). Note: the checked-in file uses build context `..` while the TEST_PLAN scenario text says context `.` — the assertion should follow the SPEC/architecture wording (build context = repo root, dockerfile `finally/Dockerfile`) and not invent a conflict.

### project-foundation-support / R4 — finally/.env.example (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions on the parsed env key set (OPENROUTER_API_KEY, LLM_MOCK, MASSIVE_API_KEY, no extra keys) or on empty/placeholder vs boolean values.

### project-foundation-support / R5 — finally/scripts/start_mac.sh (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions on `bash -n` compile, executable bit, docker run args (finally-data:/app/db, -p 8010:8010, --env-file .env), frontend/out/index.html build fallback, image-build guard, caller env preservation and `-e` forwarding, `http://localhost:8010` output.

### project-foundation-support / R6 — finally/scripts/stop_mac.sh (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions on `bash -n`, executable bit, container stop/remove commands, idempotent exit-0 path, and never removing the finally-data volume.

### project-foundation-support / R7 — finally/frontend/next-env.d.ts + build (FAIL)
- Test file planned: finally/backend/tests/test_schema.py
- Notes: NO assertions on the next-env.d.ts reference lines or next.config.js `output: 'export'`. (Build itself passes in the gate.)

### project-foundation — completed phase rows (deferred/closed)
- Tests test_health.py rows belong to completed phase `project-foundation`; not re-audited here (file exists with content).

### Future phases — DEFERRED
- core-market-infrastructure, database-portfolio-engine, watchlist-market-ui, portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release are deferred; their planned test files are not required at this phase and were not checked.

## Overall assessment
FAIL — test repair. finally/backend/tests/test_schema.py implements only the schema/seed requirement. Seven active-phase requirements (Dockerfile, docker-compose.yml, .env.example, start_mac.sh, stop_mac.sh, next-env.d.ts + build config) have no assertions anywhere. Reopen the project-foundation-support implementation bead (fin-eg2) and add source-inspection assertions to test_schema.py.
