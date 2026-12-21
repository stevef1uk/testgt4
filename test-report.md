# Test Review — project-foundation-support (recheck of repaired bead fin-eg2)

## Summary
All in-scope tests pass; phase verify passed (EXIT=0, 22 pytest passed, frontend build ok).

Recheck of the prior finding: `finally/backend/tests/test_schema.py` previously covered
only the schema/seed row. It now also exercises the seven `project-foundation-support`
packaging artifacts via source-inspection assertions. Each finding below is covered by a
real assertion against the actual committed artifact (no stubs; `grep TODO/FIXME/assert True/pass$`
found nothing).

## Per-requirement results
### project-foundation-support — schema/seed (fin-eg2) — PASS
- Test file: finally/backend/tests/test_schema.py (lines 79-245)
- Verify result: passed
- Notes: tables, defaults, UNIQUE constraints, trades/chat columns, seed rows, idempotency.

### project-foundation-support — finally/Dockerfile — PASS
- Test file: finally/backend/tests/test_schema.py (lines 282-354)
- Verify result: passed (22 passed; build ok)
- Notes: two FROM stages (exactly 2, node:20-slim frontend-builder + python:3.12-slim);
  ordered sequence (stage1 FROM < COPY finally/frontend/ ./ < npm build < stage2 FROM <
  export COPY) plus EXPOSE 8010 / uv sync --no-dev / ENTRYPOINT app.main:app; no CMD,
  no `mkdir -p /app/db`; COPY sources restricted to ALLOWED_COPY_SOURCES (no components/
  later-phase path).

### project-foundation-support — finally/docker-compose.yml — PASS
- Test file: finally/backend/tests/test_schema.py (lines 391-413)
- Verify result: passed
- Notes: dockerfile: finally/Dockerfile, build context `..` (repo root — asserted as the
  actual `context: ..` value, not a literal `.`), 8010:8010, finally-data:/app/db,
  env_file/.env, top-level volumes: finally-data, single service `finally`, no
  playwright/test service, no `command:` override.

### project-foundation-support — finally/.env.example — PASS
- Test file: finally/backend/tests/test_schema.py (lines 430-449)
- Verify result: passed
- Notes: parsed key set exactly {OPENROUTER_API_KEY, LLM_MOCK, MASSIVE_API_KEY};
  OPENROUTER placeholder, MASSIVE empty, LLM_MOCK boolean.

### project-foundation-support — finally/scripts/start_mac.sh — PASS
- Test file: finally/backend/tests/test_schema.py (lines 469-486)
- Verify result: passed
- Notes: bash -n (subprocess rc 0) and executable; `docker run` args finally-data:/app/db,
  8010:8010, --env-file .env; frontend/out/index.html guard + npm run build fallback;
  `docker image inspect finally` build guard; `${VAR:-}` caller-env preservation and
  `-e "VAR=` forwarding for all three vars; prints http://localhost:8010.

### project-foundation-support — finally/scripts/stop_mac.sh — PASS
- Test file: finally/backend/tests/test_schema.py (lines 489-539)
- Verify result: passed
- Notes: bash -n and executable; docker stop/rm finally; no `docker volume rm`, no
  `--volumes`, `finally-data` absent; idempotency exercised by running the real script
  twice against a docker stub (both exit 0) with the stub log asserting stop/rm and no
  `volume` invocation.

### project-foundation-support — next-env.d.ts + next.config.js — PASS
- Test file: finally/backend/tests/test_schema.py (lines 542-566)
- Verify result: passed
- Notes: next-env.d.ts code lines equal exactly the two standard reference lines with no
  export/function/const/fetch/declare logic; next.config.js matches `output: 'export'`.

## Out-of-scope phases (deferred)
core-market-infrastructure, database-portfolio-engine, watchlist-market-ui,
portfolio-visualisation-trading, ai-trading-assistant, application-polish, testing-release
are deferred and not audited here.

## Evidence (repaired files)
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":288,"excerpt":"assert len(froms) == 2, f\"expected exactly two FROM stages, got {froms}\""}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":393,"excerpt":"assert \"dockerfile: finally/Dockerfile\" in text"}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":431,"excerpt":"assert set(_parse_env_example()) == {"}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":485,"excerpt":"assert f'-e \"{var}=' in text, var"}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":534,"excerpt":"assert result.returncode == 0, result.stderr"}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":556,"excerpt":"assert code_lines == ["}
- Evidence: {"file":"finally/backend/tests/test_schema.py","line":566,"excerpt":"assert re.search(r\"output\\s*:\\s*['\\\"]export['\\\"]\", text)"}

## Overall assessment
PASS. Every project-foundation-support requirement now has real, source-inspecting
assertions that exercise the actual artifacts, and the phase verify command is green.
