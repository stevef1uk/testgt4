# Implementation plan — phase ai-trading-assistant

Scope: the 10 active-phase paths only. Each path has exactly one bead from `bd list --limit=0 `. No beads are created or deleted in this revision.

## Authoritative parser API (reconciled)

- Parser contract: `finally/backend/app/llm/parser.py` exports `clean_reply(raw: str | None) -> str`. It returns clean plain text (no control characters, normalized newlines, collapsed blank lines, trimmed; `None`/empty becomes `""`).
- Drift note: architecture.md line 132 lists `parse_llm_reply(raw: str) -> ParsedReply`. SPEC section 5 requires only cleaned text and names no `ParsedReply` type. The validated parser implementation is the authority for this phase, so `clean_reply` is used everywhere in this plan. The architecture.md row must be updated to `clean_reply(raw) -> str` before plan review passes; no other symbol is renamed.
- `chat_service.respond(...)` returns `clean_reply(completion(messages))`, so `parser.py` is the only place that cleans model output.

## Chat response contract (this phase)

- `POST /api/chat` returns `ChatResponse {reply: str}`, as in the validated `routes_chat.py`.
- Trade and watchlist action execution (SPEC sections 2 steps 6 and 4, and section 6) is NOT implemented by this phase's bead set. Its required files (`portfolio/engine.py`, `watchlist` routes) are owned by other phases, and the validated `chat_service.py` does not take a portfolio writer. This gap is recorded as deferred to the phase that adds trade execution. It is not silently dropped. Reviewers should treat it as a known SPEC deviation for this phase only.
- `finally/backend/app/llm/chat_service.py` does not depend on `client.py`. It receives `completion` by injection, so the transport (LiteLLM, HTTP fallback, mock) stays in `client.py` and the service only depends on `parser.py` and `prompts.py`.

## Bead map

Queue order: unresolved work first, then green beads. Dependencies are listed only where a real import exists.

### fin-byu: finally/frontend/components/ChatAssistant.test.tsx
- Scope: Vitest/RTL unit tests for the chat panel: input labelled "Chat message", "Send" button, "Chat messages" list, role="alert" error, raw JSON never rendered in bubbles.
- Architecture: architecture.md §frontend chat, SPEC frontend-ui chat section.
- Interfaces: none produced.
- Depends on: <none>
- Consumed by: finally/test/pages/chat.page.ts (fin-c3t)
- Acceptance: test renders the component and sends a message; asserts the reply appears in the list; asserts an error shows with role="alert"; asserts a stringified JSON payload is unwrapped and no `{` block renders.
- Verify: `cd finally/frontend && npm test -- ChatAssistant`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: `clean_reply(raw: str | None) -> str`, as defined above.
- Architecture: architecture.md line 132; SPEC section 5.
- Interfaces: `clean_reply(raw: str | None) -> str`
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py (fin-6jx)
- Acceptance: NUL and control characters are removed; CRLF becomes LF; three or more newlines collapse to two; None and empty return ""; surrounding whitespace is trimmed.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: `build_messages(history, user_message, prices, portfolio) -> list[dict]`. System prompt frames FinAlly as an AI trading assistant and injects live watchlist prices (`AAPL ($190.50)`) and portfolio state.
- Architecture: SPEC llm-assistant sections 2, 3, 6.
- Interfaces: `build_messages(...)`
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py (fin-6jx)
- Acceptance: every watchlist ticker appears with its live price; portfolio cash and total value appear; history is preserved in order; user message is last.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-1rp: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str` using LiteLLM via OpenRouter, direct HTTP fallback on failure or timeout, and deterministic mock when `LLM_MOCK=true`.
- Architecture: architecture.md line 133; SPEC llm-assistant section 1.
- Interfaces: `call_llm(messages) -> str`
- Depends on: <none>
- Consumed by: finally/backend/app/api/routes_chat.py (fin-3nv) via the injected completion provider
- Acceptance: with `LLM_MOCK=true` no network call is made and output is deterministic; a LiteLLM failure triggers the HTTP fallback.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: `respond(completion, history, user_message, watchlist_prices, portfolio) -> str`. Builds messages, calls the injected completion, returns `clean_reply`.
- Architecture: architecture.md §LLM; SPEC llm-assistant section 2.
- Interfaces: `CompletionFn`, `respond(...) -> str`
- Depends on: finally/backend/app/llm/parser.py (fin-ae9), finally/backend/app/llm/prompts.py (fin-1bs)
- Consumed by: finally/backend/app/api/routes_chat.py (fin-3nv)
- Acceptance: the injected completion is called exactly once with prompt messages; the return value passes through `clean_reply`; no direct import of `client.py`.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-bim: finally/backend/app/llm/__init__.py
- Scope: package marker; no re-exports.
- Architecture: architecture.md §llm package.
- Interfaces: none.
- Depends on: <none>
- Consumed by: all `app.llm.*` imports (fin-6jx, fin-3nv)
- Acceptance: the package imports without side effects.
- Verify: `cd finally/backend && uv run python -c "import app.llm"`

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` with `ChatRequest {message, history}` and `ChatResponse {reply}`. Completion and state come from FastAPI dependencies.
- Architecture: architecture.md canonical routes; SPEC api-contracts.
- Interfaces: `router` with `POST /api/chat`
- Depends on: finally/backend/app/llm/chat_service.py (fin-6jx)
- Consumed by: finally/frontend/components/ChatAssistant.tsx (fin-dsp)
- Acceptance: empty `message` is rejected by validation; a valid request returns 200 with `{reply}`.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: backend tests for parser, prompts, chat_service, client mock mode, and the chat route.
- Architecture: architecture.md test row; SPEC testing-and-e2e.
- Interfaces: none.
- Depends on: finally/backend/app/llm/parser.py (fin-ae9), finally/backend/app/llm/chat_service.py (fin-6jx), finally/backend/app/llm/client.py (fin-1rp), finally/backend/app/api/routes_chat.py (fin-3nv)
- Consumed by: phase QA gate
- Acceptance: tests cover the parser cases above, live prices in prompts, the injected-completion path, mock determinism, and the 200 and 422 route cases.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: chat panel with input (aria-label "Chat message"), "Send" button, message list (aria-label "Chat messages"), role="alert" error text, and sanitization of stringified JSON replies.
- Architecture: SPEC frontend-ui and llm-assistant section 5.
- Interfaces: default export `ChatAssistant`
- Depends on: finally/backend/app/api/routes_chat.py (fin-3nv), for the `{reply}` response shape
- Consumed by: finally/frontend/components/ChatAssistant.test.tsx (fin-byu), finally/test/pages/chat.page.ts (fin-c3t)
- Acceptance: raw JSON never renders in a bubble; errors render with role="alert".
- Verify: `cd finally/frontend && npm run build`

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object exposing `input`, `sendButton`, `messages`, `alert`, `send()`, `lastReply()`.
- Architecture: architecture.md e2e page objects; SPEC testing-and-e2e.
- Interfaces: `class ChatPage`
- Depends on: finally/frontend/components/ChatAssistant.tsx (fin-dsp), for the selectors
- Consumed by: finally/test/specs/chat.spec.ts
- Acceptance: selectors match the component labels above; `lastReply()` returns null on an empty list.
- Verify: `cd finally/test && npx tsc --noEmit`

## Acceptance tightening

- Phase gate: `test -f` for all 10 paths, `LLM_MOCK=true uv run pytest tests/test_llm.py -q`, and `npm run build` must pass together.
- The deferred trade and watchlist execution is excluded from this gate by design and tracked for its owning phase.

## Plan status (structured)

- Open implement beads: fin-byu (in progress); all others are closed and green.
- Deferred to later phases: trade and watchlist auto-execution (SPEC llm-assistant sections 2 and 6).
