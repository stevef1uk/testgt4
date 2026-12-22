# Implementation plan — ai-trading-assistant

Active phase: `ai-trading-assistant` (AI Trading Assistant). Scope is limited to the 10 `required_files` of this phase. Later phases get their own beads.

## Bead map

### fin-3uz: finally/backend/app/llm/__init__.py
- Scope: package marker for `finally/backend/app/llm/`; re-export only the public names of client, prompts, parser and chat_service.
- Architecture: architecture.md, LLM assistant section (`finally/backend/app/llm/*`).
- Interfaces: none beyond re-exports.
- Depends on: `finally/backend/app/llm/client.py`, `finally/backend/app/llm/prompts.py`, `finally/backend/app/llm/parser.py`, `finally/backend/app/llm/chat_service.py`.
- Consumed by: `finally/backend/app/api/routes_chat.py`.
- Acceptance:
  - Importing `app.llm` succeeds with no network calls and no `LLM_MOCK` set.
  - Contains no prompt text, parsing logic or HTTP code.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-291: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str` using LiteLLM via OpenRouter (`openrouter/openai/gpt-oss-120b`, Cerebras provider), with direct HTTP POST fallback on LiteLLM failure or timeout, and deterministic mock output when `LLM_MOCK=true`.
- Architecture: architecture.md `finally/backend/app/llm/client.py`; SPEC section 1.
- Interfaces: `async def call_llm(messages: list[dict]) -> str`.
- Depends on: environment `OPENROUTER_API_KEY`, `LLM_MOCK`.
- Consumed by: `finally/backend/app/llm/chat_service.py`.
- Acceptance:
  - With `LLM_MOCK=true` the function returns a deterministic string and makes no network call.
  - The fallback path is taken when the LiteLLM call raises or times out.
  - Owns no prompt text.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-e6s: finally/backend/app/api/routes_chat.py
- Scope: `router` exposing `POST /api/chat` that delegates to chat_service and returns `ChatResponse`.
- Architecture: architecture.md canonical route table and chat response contract.
- Interfaces: `POST /api/chat` with request `{"message": str}` (optional `history`); response `{"reply": str, "actions": [{"type": "trade"|"watchlist", "ok": bool, "detail": str, "ticker": str, "side": str|null, "quantity": int|null}]}`.
- Depends on: `finally/backend/app/llm/chat_service.py`, `finally/backend/app/api/schemas.py` (`ChatRequest`, `ChatResponse`).
- Consumed by: `finally/backend/app/api/__init__.py` (router registration).
- Acceptance:
  - Message "buy 1 AAPL" returns HTTP 200 with `reply` and `actions`.
  - Empty message returns HTTP 422.
  - Route path is exactly `/api/chat`; no alias routes.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: chat execution flow: load portfolio and live watchlist prices, load history from `chat_messages`, build prompt, call client, parse, auto-execute trades and watchlist changes, persist both messages with executed actions JSON.
- Architecture: SPEC section 2; architecture.md `chat_service.apply_actions`.
- Interfaces: `apply_actions` runs every returned `trade` through `execute_trade` with no confirmation; watchlist add/remove go through the repository.
- Depends on: `finally/backend/app/llm/prompts.py`, `finally/backend/app/llm/client.py`, `finally/backend/app/llm/parser.py`, portfolio engine and repository (earlier phases).
- Consumed by: `finally/backend/app/api/routes_chat.py`.
- Acceptance:
  - (A) "buy 1 AAPL" yields one trade action ok true; GET /api/portfolio shows AAPL quantity 1 and reduced cash.
  - (B) "sell 1 AAPL" with no holdings yields ok false (no short selling); state unchanged.
  - (C) buy exceeding cash yields ok false with insufficient-cash detail; state unchanged.
  - (D) watchlist add PYPL persists; remove deletes it.
  - (E) assistant row in `chat_messages` stores executed actions JSON.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: `clean_reply(raw)` returns plain text; `parse_structured_reply(raw)` returns `ParsedReply` by inspecting keys `reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`, plus optional `trade` and `watchlist`.
- Architecture: architecture.md `parser.py`; SPEC section 5.
- Interfaces: `def clean_reply(raw: str | None) -> str`; `def parse_structured_reply(raw: str | None) -> ParsedReply`.
- Depends on: none.
- Consumed by: `finally/backend/app/llm/chat_service.py`.
- Acceptance:
  - Action-shaped JSON `{"action": "buy", "ticker": "AAPL", "quantity": 2}` becomes a confirmation string such as `Order BUY 2 AAPL: executed.`.
  - Stringified JSON is unwrapped; raw `{...}` text never returned.
  - Malformed input and a JSON object embedded in prose are handled without raising.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: prompt builder: system message framing "FinAlly, an AI trading assistant", live portfolio and watchlist context with real prices, history, user message.
- Architecture: SPEC sections 3 and 6; architecture.md `prompts.py`.
- Interfaces: a builder function returning the messages list for `call_llm`.
- Depends on: none (receives data as arguments).
- Consumed by: `finally/backend/app/llm/chat_service.py`.
- Acceptance:
  - The built prompt contains the live price string for each watchlist ticker, e.g. `AAPL ($190.50)`.
  - Contains no network or database calls.
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: backend LLM tests run with `LLM_MOCK=true`.
- Architecture: architecture.md `test_llm.py` list; acceptance mapping item 4.
- Interfaces: pytest tests against `POST /api/chat`, parser, prompts and chat_service.
- Depends on: `fin-3uz`, `fin-291`, `fin-e6s`, `fin-6jx`, `fin-ae9`, `fin-1bs` outputs.
- Consumed by: testing-release gate.
- Acceptance:
  - Covers multi-key parsing (reply, response, message, content, action, error, suggestion), action-shaped JSON, stringified JSON, malformed responses, injected completion in prose.
  - Covers live prices in prompts, mock determinism, trade validation errors surfaced in `actions`, POST /api/chat 200 with `reply` and `actions`, empty message 422.
  - No trivial always-pass tests (`assert True`, import-only).
- Verify: `cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: chat panel with a message input, a Send button, a loading state, and rendered bubbles. Executed trades show a "Trade Fill" badge; failed actions show inline error with role="alert". Raw JSON never renders.
- Architecture: SPEC section 5 (frontend sanitization); architecture.md frontend `ChatAssistant`.
- Interfaces: component default export; calls `POST /api/chat`.
- Depends on: `finally/backend/app/api/routes_chat.py` contract.
- Consumed by: `finally/frontend/app/page.tsx` (application-polish).
- Acceptance:
  - Real controls: input with accessible label, Send button, event handlers that call fetch and update React state.
  - Renders the reply text with JSON sanitized; never a `{...}` block in a bubble.
  - Shows a loading indicator while awaiting the response.
- Verify: `cd finally/frontend && npm run build`

### fin-5sz: finally/frontend/components/ChatAssistant.test.tsx
- Scope: component tests for sanitization and the loading state.
- Architecture: architecture.md Unit tests (frontend).
- Interfaces: tests import `ChatAssistant`.
- Depends on: `finally/frontend/components/ChatAssistant.tsx`.
- Consumed by: none.
- Acceptance:
  - A stringified JSON reply renders as plain text.
  - While the request is pending the loading state is shown.
  - Tests assert rendered output, not only element presence.
- Verify: `cd finally/frontend && npm run build`

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object for the chat panel.
- Architecture: architecture.md E2E page objects; selectors keyed on `data-testid` and `aria-label`.
- Interfaces: class `ChatPage` with locators for the message input, Send button, and assistant bubbles.
- Depends on: `finally/frontend/components/ChatAssistant.tsx` selectors.
- Consumed by: `finally/test/specs/chat.spec.ts` (application-polish).
- Acceptance:
  - Locators resolve against the rendered ChatAssistant.
  - Provides a method to type a message and click Send, used by the chat spec.
- Verify: `test -f finally/test/pages/chat.page.ts`

## Phase context

- Phase verification: `test -f finally/backend/app/llm/__init__.py && test -f finally/backend/app/llm/client.py && test -f finally/backend/app/llm/prompts.py && test -f finally/backend/app/llm/parser.py && test -f finally/backend/app/llm/chat_service.py && test -f finally/backend/app/api/routes_chat.py && test -f finally/backend/tests/test_llm.py && test -f finally/frontend/components/ChatAssistant.tsx && test -f finally/frontend/components/ChatAssistant.test.tsx && test -f finally/test/pages/chat.page.ts && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)`
- Closed beads (`fin-6jx`, `fin-ae9`, `fin-1bs`, `fin-94f`, `fin-dsp`, `fin-c3t`) have files on disk; QA rework reopens them if content is missing or stubbed.
- Queue order: unresolved beads (`fin-3uz`, `fin-291`, `fin-e6s`, `fin-5sz`) lead; closed-but-verified beads follow.
