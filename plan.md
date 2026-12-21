# Implementation plan: ai-trading-assistant

## Queue order

Unresolved work first, already-green artifacts last. The phase-level verify (`test -f` for all 10 paths, `tests/test_llm.py`, `npm run build`) is a shared gate and only passes once every file exists. Each bead is closed against its own file check during the run. The shared gate is the phase exit check and is not weakened.

## Bead map

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: prompt builder that injects live prices, portfolio cash/total value/positions, recent chat history, and the user message into the system prompt (SPEC llm-assistant).
- Architecture: finally/backend/app/llm/prompts.py row in architecture.md, LLM section.
- Interfaces: prompt text builder used by chat_service.py (`build_messages`, per architecture).
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: system message contains the "FinAlly, an AI trading assistant" identity line; prices formatted as `TICKER ($price)` with two decimals; cash and total value formatted with thousands separators.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/llm/prompts.py`

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: resilient parser that extracts the assistant text and the structured actions JSON (trades, watchlist changes) from raw LLM output, tolerating malformed or fenced JSON.
- Architecture: finally/backend/app/llm/parser.py row in architecture.md.
- Interfaces: parse function returning clean text and a list of actions (per architecture).
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: malformed JSON yields empty actions and the text without JSON fences; valid action blocks are returned unchanged.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/llm/parser.py`

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: orchestrates a chat turn: build prompt, call the LLM via client.py, parse the reply, auto-execute trades and watchlist changes, persist user and assistant messages with executed actions JSON.
- Architecture: finally/backend/app/llm/chat_service.py row in architecture.md.
- Interfaces: async chat handler used by routes_chat.py (per architecture).
- Depends on: finally/backend/app/llm/client.py, finally/backend/app/llm/prompts.py, finally/backend/app/llm/parser.py
- Consumed by: finally/backend/app/api/routes_chat.py, finally/backend/tests/test_llm.py
- Acceptance: a duplicate watchlist add or removal of a ticker not on the watchlist is reported without duplicate rows or other state changes; user and assistant messages are stored with the executed actions JSON.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/llm/chat_service.py`

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` accepts `{message}` and returns the complete JSON response with the assistant message and executed actions.
- Architecture: finally/backend/app/api/routes_chat.py row and api-contracts section.
- Interfaces: `POST /api/chat` route (per api-contracts).
- Depends on: finally/backend/app/llm/chat_service.py
- Consumed by: finally/backend/tests/test_llm.py
- Acceptance: request body `{message}` is validated; response contains the assistant message and actions array.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/api/routes_chat.py`

### fin-94f: finally/backend/tests/test_llm.py
- Scope: tests for the LLM path under `LLM_MOCK=true`, covering prompt, parser, chat service, and the chat route.
- Architecture: finally/backend/tests/test_llm.py row in architecture.md and testing-and-e2e spec.
- Interfaces: none (test module).
- Depends on: finally/backend/app/llm/chat_service.py, finally/backend/app/api/routes_chat.py
- Consumed by: phase verify gate.
- Acceptance: a trade request yields an executed trade reflected in the response; a duplicate watchlist add is reported without duplicate rows; user and assistant messages persist with actions JSON.
- Verify: `cd fin/mayor/rig/finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: chat panel that posts messages to `POST /api/chat` and renders assistant replies and executed actions.
- Architecture: finally/frontend/components/ChatAssistant.tsx row and frontend-ui spec.
- Interfaces: default-exported React component `ChatAssistant` (per architecture).
- Depends on: finally/backend/app/api/routes_chat.py
- Consumed by: finally/frontend/components/ChatAssistant.test.tsx, finally/test/pages/chat.page.ts
- Acceptance: submitting a message calls the chat endpoint; the returned actions are shown in the response area.
- Verify: `cd fin/mayor/rig/finally/frontend && npm run build`

### fin-byu: finally/frontend/components/ChatAssistant.test.tsx
- Scope: component tests for ChatAssistant with a mocked chat endpoint.
- Architecture: finally/frontend/components/ChatAssistant.test.tsx row in architecture.md.
- Interfaces: none (test module).
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: phase verify gate.
- Acceptance: rendering shows the input; a submitted message appears in the transcript; an action in the response is listed.
- Verify: `cd fin/mayor/rig/finally/frontend && npm run build`

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object for the chat panel (send message, read last reply).
- Architecture: finally/test/pages/chat.page.ts row in architecture.md and testing-and-e2e spec.
- Interfaces: page object class with send and read-reply methods (per architecture).
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: finally/test/specs/chat.spec.ts
- Acceptance: the page object locates the input and submit control from ChatAssistant.tsx and returns the latest assistant text.
- Verify: `cd fin/mayor/rig && test -f finally/test/pages/chat.page.ts`

### fin-1rp: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str` using LiteLLM, falling back to direct OpenRouter HTTP, with a deterministic mock when `LLM_MOCK=true`.
- Architecture: finally/backend/app/llm/client.py row in architecture.md (closed; file on disk).
- Interfaces: `async def call_llm(messages) -> str`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `LLM_MOCK=true` returns deterministic text without network access.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/llm/client.py`

### fin-bim: finally/backend/app/llm/__init__.py
- Scope: package marker exporting the LLM modules needed by the API layer.
- Architecture: finally/backend/app/llm/__init__.py row in architecture.md (closed; file on disk).
- Interfaces: package import surface (per architecture).
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `import app.llm` succeeds.
- Verify: `cd fin/mayor/rig && .venv/bin/python3 -m compileall -q finally/backend/app/llm/__init__.py`

## Future considerations
- Phase-level verify in SPEC/architecture is the exit gate and is out of scope for per-bead closure.
