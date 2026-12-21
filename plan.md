# Implementation plan: ai-trading-assistant

Active phase: `ai-trading-assistant` (depends on `portfolio-visualisation-trading`).

## Phase gate (explicit verification command)

The phase is accepted only when this exact command passes from the town root:

`test -f finally/backend/app/llm/__init__.py && test -f finally/backend/app/llm/client.py && test -f finally/backend/app/llm/prompts.py && test -f finally/backend/app/llm/parser.py && test -f finally/backend/app/llm/chat_service.py && test -f finally/backend/app/api/routes_chat.py && test -f finally/backend/tests/test_llm.py && test -f finally/frontend/components/ChatAssistant.tsx && test -f finally/frontend/components/ChatAssistant.test.tsx && test -f finally/test/pages/chat.page.ts && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)`

All 10 `test -f` checks, the pytest run with `LLM_MOCK=true`, and the frontend build must pass together.

## Bead map

Execution order: unresolved work first (`fin-bim` is in_progress), then dependency order. Each bead's `Depends on:` lists the beads whose exports it imports.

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
- Architecture: Module / bead ownership row for `client.py`; SPEC section 1 (provider, fallback, mock mode).
- Interfaces: `async def call_llm(messages) -> str`
- Depends on: fin-bim
- Consumed by: fin-6jx
- Acceptance: with `LLM_MOCK=true` the function returns a deterministic string with no network calls; with LiteLLM raising, the HTTP fallback is invoked exactly once; prompt text is not defined here.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: prompt builder that injects live watchlist ticker prices (for example `AAPL ($190.50)`) and current portfolio state (cash, positions, total value) into the system and user messages, plus recent chat history.
- Architecture: Module / bead ownership (prompt text lives here, not in client.py); SPEC section 2 step 1 and section 3 (live price context).
- Interfaces: prompt-builder functions named in architecture.md only; no other exports.
- Depends on: fin-bim
- Consumed by: fin-6jx
- Acceptance: the built prompt contains every watchlist ticker symbol and its latest price from the `PriceCache`; the portfolio cash value `$10,000` seed appears when no trades exist; the system message frames the model as "FinAlly, an AI trading assistant".
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: `def parse_llm_reply(raw: str) -> ParsedReply`; resilient multi-key parsing of structured LLM output (`reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`); extracts trade and watchlist actions as validated structures; guarantees clean natural-language text (never raw `{...}` JSON) for display.
- Architecture: Module / bead ownership row for `parser.py`; SPEC section 4 (output schema) and section 5 (resilient parser).
- Interfaces: `def parse_llm_reply(raw: str) -> ParsedReply`
- Depends on: fin-bim
- Consumed by: fin-6jx, fin-94f
- Acceptance: handles well-formed multi-key JSON, malformed JSON, and empty input without raising; returns clean text with no braces from JSON envelopes; trade actions are extracted as validated structures; watchlist add and remove actions (`{"watchlist": {"action": "add" | "remove", "ticker": ...}}` form as defined in architecture) are extracted as validated structures.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: orchestrates one chat turn: load portfolio and watchlist context, build prompt (prompts.py), call client (client.py), parse reply (parser.py), auto-execute valid trades through `execute_trade`, auto-apply valid watchlist changes through the watchlist repository, persist user and assistant messages with executed `actions` JSON through the repository.
- Architecture: LLM assistant component; SPEC section 2 steps 1 to 7 and section 6 (auto-execution, no confirmation).
- Interfaces: consumes `call_llm`, `parse_llm_reply`, `execute_trade(repo, cache, ticker, quantity, side)`, and watchlist add/remove functions from `finally/backend/app/portfolio/repository.py`.
- Depends on: fin-1rp, fin-1bs, fin-ae9
- Consumed by: fin-3nv, fin-94f
- Acceptance:
  - An auto-executed valid trade is reflected in the portfolio (cash and positions change).
  - An invalid trade (insufficient cash or overselling) is rejected and reported in the response without changing state.
  - A valid AI-triggered watchlist add inserts the ticker into the watchlist and the change is reported in the response actions.
  - A valid AI-triggered watchlist remove deletes the ticker and the change is reported in the response actions.
  - An invalid watchlist change (adding a duplicate ticker, removing a ticker not on the watchlist) is reported without creating duplicate rows or changing other state.
  - User and assistant chat messages are stored with the executed actions JSON.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` handler that accepts `{message}` and returns a complete JSON response with the assistant message and executed actions (trade fills and watchlist changes).
- Architecture: HTTP + entrypoint integration; canonical route table row `POST /api/chat`; `ChatRequest` and `ChatResponse` in `schemas.py`.
- Interfaces: route `POST /api/chat` (verbatim from SPEC; no aliases).
- Depends on: fin-6jx
- Consumed by: fin-94f, fin-dsp
- Acceptance: returns 200 with a `message` string and an actions list; an executed trade appears in the response actions; an AI-triggered watchlist change appears in the response actions; no token streaming; no extra convenience routes are added.
- Verify: `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: backend unit tests run with `LLM_MOCK=true`: multi-key parsing, malformed responses, empty reply, trade validation errors (rejected oversell), AI-triggered watchlist add and remove (valid and invalid), and the `POST /api/chat` happy path with clean text.
- Architecture: Unit tests section (`test_llm.py`, run with `LLM_MOCK=true`).
- Interfaces: tests only; no production exports.
- Depends on: fin-bim, fin-ae9, fin-6jx, fin-3nv
- Consumed by: <none>
- Acceptance: test cases cover multi-key parsing, malformed JSON, empty reply, rejected oversell, a valid AI-triggered watchlist add, a valid AI-triggered watchlist remove, a rejected duplicate watchlist add, and a successful mocked chat turn with clean text.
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
