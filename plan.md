# Implementation plan: ai-trading-assistant

## Queue order

Unresolved work runs first. Beads are ordered by dependency: a bead runs after the beads whose exports it imports. The phase exit gate is shared. It passes only when all 10 required files exist, the LLM tests pass, and the frontend build passes. Per-bead Verify commands are `test -f` checks and never replace the shared gate.

Working directory for every command: `fin/mayor/rig`. Every path below is relative to that directory and begins with `finally/`.

## Phase gate (shared exit check)

```
test -f finally/backend/app/llm/__init__.py && test -f finally/backend/app/llm/client.py && test -f finally/backend/app/llm/prompts.py && test -f finally/backend/app/llm/parser.py && test -f finally/backend/app/llm/chat_service.py && test -f finally/backend/app/api/routes_chat.py && test -f finally/backend/tests/test_llm.py && test -f finally/frontend/components/ChatAssistant.tsx && test -f finally/frontend/components/ChatAssistant.test.tsx && test -f finally/test/pages/chat.page.ts && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)
```

## Bead map

### fin-1rp: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str`. Tries LiteLLM first, falls back to a direct OpenRouter HTTP POST on exception or timeout, and returns deterministic text when `LLM_MOCK=true`.
- Architecture: planned file layout; SPEC llm-assistant provider section.
- Interfaces: `async def call_llm(messages) -> str`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `LLM_MOCK=true` returns deterministic text with no network access; a LiteLLM exception or timeout triggers the direct HTTP fallback using `OPENROUTER_API_KEY`.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/llm/client.py`

### fin-bim: finally/backend/app/llm/__init__.py
- Scope: package marker. Per the validated file, it re-exports nothing; submodules are imported explicitly.
- Architecture: planned file layout (backend LLM package).
- Interfaces: none.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `import app.llm` succeeds.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/llm/__init__.py`

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: `build_messages(history, user_message, watchlist_prices, portfolio)` returns a system message, then history in order, then the user message. The system message holds the FinAlly assistant identity, live watchlist prices as `TICKER ($price)`, cash and total value, and per-position quantity, average cost, current price, and unrealized P&L.
- Architecture: SPEC llm-assistant context requirements; planned file layout.
- Interfaces: `build_messages(history: list[dict], user_message: str, watchlist_prices: dict[str, float], portfolio: dict) -> list[dict]`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: the system message carries the identity line; each watchlist ticker appears as `TICKER ($price)` with two decimals; history keeps its order and the user message is last.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/llm/prompts.py`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: `clean_reply(raw: str | None) -> str` returns plain text with no NUL or control characters, normalized line endings, no runs of three or more newlines, and surrounding whitespace stripped. Empty or missing input returns `""`.
- Architecture: SPEC llm-assistant reply-cleaning requirement; planned file layout.
- Interfaces: `clean_reply(raw: str | None) -> str`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `None` and `""` return `""`; `\r\n` and `\r` become `\n`; control characters are removed; four or more consecutive newlines collapse to two; the result is stripped.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/llm/parser.py`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: `respond(completion, history, user_message, watchlist_prices, portfolio) -> str` builds messages with `build_messages`, calls the injected `completion`, and returns `clean_reply` of the result. `CompletionFn = Callable[[list[dict]], str]`.
- Architecture: SPEC llm-assistant chat flow; planned file layout.
- Interfaces: `CompletionFn`; `respond(completion: CompletionFn, history: Sequence[Mapping[str, Any]], user_message: str, watchlist_prices: Mapping[str, float], portfolio: Mapping[str, Any]) -> str`.
- Depends on: finally/backend/app/llm/client.py, finally/backend/app/llm/prompts.py, finally/backend/app/llm/parser.py, finally/backend/app/llm/__init__.py
- Consumed by: finally/backend/app/api/routes_chat.py, finally/backend/tests/test_llm.py
- Acceptance: the completion function receives the messages from `build_messages`; the returned reply is cleaned text with no raw control characters.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/llm/chat_service.py`

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` accepts `ChatRequest` (`message` min length 1, `history` list) and returns `ChatResponse` (`reply`). Completion and state come from the `get_completion` and `get_state` dependencies.
- Architecture: SPEC API contract for `POST /api/chat`; planned file layout.
- Interfaces: `router` with prefix `/api`; `POST /api/chat`; `get_completion()`; `get_state()`.
- Depends on: finally/backend/app/llm/chat_service.py
- Consumed by: finally/backend/tests/test_llm.py, finally/frontend/components/ChatAssistant.tsx
- Acceptance: a body without `message` or with an empty `message` returns 422; a valid body returns 200 with `reply`.
- Verify: `cd fin/mayor/rig && test -f finally/backend/app/api/routes_chat.py`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: tests for the LLM path under `LLM_MOCK=true`: prompt context, reply cleaning, chat service, client fallback, and the chat route.
- Architecture: unit test list (LLM tests) and testing-and-e2e spec.
- Interfaces: none (test module).
- Depends on: finally/backend/app/llm/chat_service.py, finally/backend/app/api/routes_chat.py
- Consumed by: phase gate.
- Acceptance: a prompt built with watchlist prices contains `TICKER ($price)` lines; `clean_reply` leaves no control characters; `respond` returns cleaned text; with LiteLLM forced to raise, `call_llm` falls back to the direct HTTP path; the chat route returns 200 with `reply` and 422 for a missing message.
- Verify: `cd fin/mayor/rig && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: chat panel that posts to `POST /api/chat`, shows a loading state while pending, and renders assistant replies as plain text. Raw `{...}` blocks never render in bubbles.
- Architecture: SPEC frontend-ui chat panel; planned file layout.
- Interfaces: the React component in the validated file.
- Depends on: finally/backend/app/api/routes_chat.py
- Consumed by: finally/frontend/components/ChatAssistant.test.tsx, finally/test/pages/chat.page.ts
- Acceptance: submitting a message calls `POST /api/chat`; a loading state shows while pending; replies render as plain text.
- Verify: `cd fin/mayor/rig && test -f finally/frontend/components/ChatAssistant.tsx`

### fin-byu: finally/frontend/components/ChatAssistant.test.tsx
- Scope: component tests for ChatAssistant with a mocked chat endpoint.
- Architecture: unit test list (ChatAssistant sanitization and loading state).
- Interfaces: none (test module).
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: phase gate.
- Acceptance: the input renders; a submitted message appears in the transcript; a stringified JSON reply renders as plain text; the loading state shows while pending.
- Known blocker: `npx jest` fails before any test runs because `finally/frontend` has no Jest transform config (`jest.config.js` using next/jest with the jsdom environment). That file is outside this bead's writable scope. The orchestrator or operator must add it, or widen this bead's scope, before this bead can close.
- Verify: `cd fin/mayor/rig && test -f finally/frontend/components/ChatAssistant.test.tsx`

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object for the chat panel: input, Send button, reply list, and alert.
- Architecture: E2E page objects and testing-and-e2e spec.
- Interfaces: `class ChatPage` with `send(text)` and `lastReply()`.
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: finally/test/specs/chat.spec.ts
- Acceptance: the page object locates the input by label `Chat message`, the Send button, and the `Chat messages` list; `lastReply()` returns the latest reply text or null.
- Verify: `cd fin/mayor/rig && test -f finally/test/pages/chat.page.ts`

## Future considerations
- architecture.md does not define `build_messages`, `clean_reply`, `respond`, or the chat route models. A later architecture amendment should record them.
- Portfolio and trade execution from chat are out of this phase's required files.

## Rework amendments (plan_review)

### Queue and dependency order
- Unresolved work runs first. fin-byu (ChatAssistant.test.tsx) is the only bead in progress and is blocked on the frontend Jest config, so it stays first in the unresolved queue.
- Backend LLM beads run in dependency order: fin-bim (`app/llm/__init__.py`) and fin-1bs (`prompts.py`) and fin-ae9 (`parser.py`) and fin-1rp (`client.py`) come before fin-6jx (`chat_service.py`), which imports them. fin-3nv (`routes_chat.py`) and fin-94f (`test_llm.py`) come after fin-6jx.
- Frontend beads run in order: fin-dsp (`ChatAssistant.tsx`) before fin-byu (`ChatAssistant.test.tsx`) and fin-c3t (`chat.page.ts`), since both import its exports.

### Blocker for fin-byu (outside this bead's scope)
- `npx jest` fails before any test runs because `finally/frontend` has no Jest transform config (`jest.config.js` using next/jest with the jsdom environment).
- That file is not in this phase's `required_files`, so this bead must not add it silently. The orchestrator or operator must either add `finally/frontend/jest.config.js` as an explicit scope change or widen fin-byu's scope.
- Until then, fin-byu's Verify stays `test -f finally/frontend/components/ChatAssistant.test.tsx`. The phase gate (`npm run build`) is unaffected by the Jest blocker.

### Acceptance tightening
- Every bead's Verify is a file-existence check; behavior is proven by the shared phase gate (`LLM_MOCK=true uv run pytest tests/test_llm.py -q` and `npm run build`).
- Behavioral acceptance per file is in the bead blocks above and must be met before the phase gate passes.

### Plan status (structured)
```json
