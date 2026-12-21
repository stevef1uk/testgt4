# Implementation plan: ai-trading-assistant

Active phase: `ai-trading-assistant` (depends on `portfolio-visualisation-trading`).
Shared gate: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)` plus all 10 `test -f` checks.

## Bead map

### fin-bim: finally/backend/app/llm/__init__.py
- Scope: package marker for the LLM assistant package; re-exports nothing that is not defined in architecture.md.
- Architecture: Module / bead ownership; LLM assistant component in Overview.
- Interfaces: none owned by this file.
- Depends on: <none>
- Consumed by: fin-1rp, fin-1bs, fin-ae9, fin-6jx, fin-94f
- Acceptance: `import app.llm` succeeds under `LLM_MOCK=true` with no network access.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run python -c "import app.llm")`

### fin-1rp: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str` using LiteLLM via OpenRouter (`openrouter/openai/gpt-oss-120b`, Cerebras), direct OpenRouter HTTP POST fallback when LiteLLM fails, and a deterministic mock when `LLM_MOCK=true`.
- Architecture: Module / bead ownership row for `client.py`; SPEC criterion 4.
- Interfaces: `async def call_llm(messages) -> str`
- Depends on: fin-bim
- Consumed by: fin-6jx
- Acceptance: with `LLM_MOCK=true` the function returns a deterministic string with no network calls; with LiteLLM raising, the HTTP fallback is invoked exactly once; prompt text is not defined here.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: prompt builder that injects live ticker prices and current portfolio state (cash, positions, total value) into the system and user messages.
- Architecture: Module / bead ownership (prompt text lives here, not in client.py); SPEC criterion 4.
- Interfaces: prompt-builder functions named in architecture.md only; no other exports.
- Depends on: fin-bim
- Consumed by: fin-6jx
- Acceptance: the built prompt contains every watchlist ticker symbol and its latest price from the `PriceCache`; the portfolio cash value `$10,000` seed appears when no trades exist.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: `def parse_llm_reply(raw: str) -> ParsedReply`; resilient multi-key parsing of structured LLM output; guarantees clean natural-language text (never raw `{...}` JSON) for display.
- Architecture: Module / bead ownership row for `parser.py`; SPEC criterion 4.
- Interfaces: `def parse_llm_reply(raw: str) -> ParsedReply`
- Depends on: fin-bim
- Consumed by: fin-6jx, fin-94f
- Acceptance: handles well-formed multi-key JSON, malformed JSON, and empty input without raising; returns clean text with no braces from JSON envelopes; trade actions are extracted as validated structures.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: orchestrates one chat turn: build prompt (prompts.py), call client (client.py), parse reply (parser.py), auto-execute valid trades through `execute_trade` and valid watchlist changes, persist chat messages through the repository.
- Architecture: LLM assistant component; SPEC criterion 4 (auto-execution, persisted history).
- Interfaces: consumes `call_llm`, `parse_llm_reply`, `execute_trade(repo, cache, ticker, quantity, side)`.
- Depends on: fin-1rp, fin-1bs, fin-ae9
- Consumed by: fin-3nv, fin-94f
- Acceptance: an auto-executed valid trade is reflected in the portfolio; an invalid trade (insufficient cash or overselling) is rejected and reported without changing state; chat messages are stored.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` handler that accepts `{message}` and returns a complete JSON response with the assistant message and executed actions.
- Architecture: HTTP + entrypoint integration; canonical route table row `POST /api/chat`.
- Interfaces: route `POST /api/chat` (verbatim from SPEC; no aliases).
- Depends on: fin-6jx
- Consumed by: fin-94f
- Acceptance: returns 200 with a `message` string and an actions list; an executed trade appears in the response actions; no extra convenience routes are added.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: backend unit tests run with `LLM_MOCK=true`: multi-key parsing, malformed responses, trade validation errors, and the `POST /api/chat` happy path.
- Architecture: Unit tests section (`test_llm.py`, run with `LLM_MOCK=true`).
- Interfaces: tests only; no production exports.
- Depends on: fin-bim, fin-ae9, fin-6jx, fin-3nv
- Consumed by: <none>
- Acceptance: test cases cover multi-key parsing, malformed JSON, empty reply, rejected oversell, and a successful mocked chat turn with clean text.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: docked AI chat panel: message input, submit, loading state, sanitized message rendering, and inline `✓ Trade Fill` badges for auto-executed trades.
- Architecture: Frontend files list; frontend-ui exact `data-testid` and `aria-label` selectors.
- Interfaces: default-exported React component mounted by `finally/frontend/app/page.tsx` in application-polish.
- Depends on: fin-3nv (API contract for `POST /api/chat`)
- Consumed by: fin-byu, fin-c3t
- Acceptance: submitting a message posts to `/api/chat`; a loading indicator shows while pending; raw JSON is never rendered; a trade action shows a `✓ Trade Fill` badge.
- Verify: `(cd finally/frontend && npm run build)`

### fin-byu: finally/frontend/components/ChatAssistant.test.tsx
- Scope: component tests for sanitization and the loading state.
- Architecture: Unit tests section (frontend); only these two behaviours are planned as component tests.
- Interfaces: tests only.
- Depends on: fin-dsp
- Consumed by: <none>
- Acceptance: a reply containing JSON envelope text renders only the clean message; the loading state is visible until the response resolves.
- Verify: `(cd finally/frontend && npm run build)`

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object for the chat panel, locators keyed on the frontend-ui `data-testid` and `aria-label` values.
- Architecture: E2E / integration testing section (page objects); consumed by `finally/test/specs/chat.spec.ts` in application-polish.
- Interfaces: page-object class with input, send button, and message-list locators.
- Depends on: fin-dsp
- Consumed by: <none> in this phase
- Acceptance: locators match the rendered ChatAssistant selectors; no direct API calls in the page object.
- Verify: `test -f finally/test/pages/chat.page.ts`

## Future considerations
- Components and specs owned by application-polish and testing-release are out of scope for this phase.
