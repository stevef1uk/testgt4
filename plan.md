# Implementation plan: ai-trading-assistant

## Queue order

Unresolved work runs first, and already-green artifacts run last. The phase exit gate is a shared check that passes only once all 10 required files exist and the LLM tests and frontend build pass. Each bead is closed against its own `test -f` check. The shared gate is never weakened or replaced by per-file compile checks.

Working directory for every Verify command: the rig working directory `fin/mayor/rig` (run from town root as `cd fin/mayor/rig` first). All paths below are relative to that directory and begin with `finally/`.

## Phase gate (shared, exit check for ai-trading-assistant)

The phase is complete only when this full gate passes, run from `fin/mayor/rig`:

```
test -f finally/backend/app/llm/__init__.py && test -f finally/backend/app/llm/client.py && test -f finally/backend/app/llm/prompts.py && test -f finally/backend/app/llm/parser.py && test -f finally/backend/app/llm/chat_service.py && test -f finally/backend/app/api/routes_chat.py && test -f finally/backend/tests/test_llm.py && test -f finally/frontend/components/ChatAssistant.tsx && test -f finally/frontend/components/ChatAssistant.test.tsx && test -f finally/test/pages/chat.page.ts && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q) && (cd finally/frontend && npm run build)
```

This covers all 10 `test -f` checks, the backend LLM test run `(cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`, and the frontend build `(cd finally/frontend && npm run build)`. It is the exit gate for this phase and is not replaced by per-file checks.

## Bead map

### fin-1bs: finally/backend/app/llm/prompts.py
- Scope: prompt builder exposing `SYSTEM_PROMPT` and `build_messages(history, user_message, watchlist_prices, portfolio)` as defined in "LLM module contracts" below.
- Architecture: planned file layout, LLM assistant component, and the SPEC llm-assistant live-price requirement.
- Interfaces: `SYSTEM_PROMPT: str`; `def build_messages(history: list[dict], user_message: str, watchlist_prices: dict[str, float], portfolio: dict) -> list[dict]`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: the system message contains the "FinAlly, an AI trading assistant" identity line; every watchlist ticker appears as `TICKER ($price)` with two decimals (for example `AAPL ($190.50)`), so live prices are in context; cash and total value use thousands separators; each position shows quantity, average cost, current price, and unrealized P&L; history keeps its order and the user message is last.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/llm/prompts.py`. The phase gate above is the authoritative check.

### fin-ae9: finally/backend/app/llm/parser.py
- Scope: resilient parser `parse_llm_reply(raw: str) -> ParsedReply` that returns clean natural-language text plus an optional trade and watchlist actions. Pure function, no network.
- Architecture: planned file layout, LLM assistant component, and SPEC llm-assistant section 5 (resilient parser).
- Interfaces: `@dataclass class ParsedReply` (`reply: str`, `trade: dict | None`, `watchlist_actions: list[dict]`); `def parse_llm_reply(raw: str) -> ParsedReply`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: a `reply` (or `response`, `message`, `content`) key returns that text as `reply` with no JSON braces left in it; an action-shaped object such as `{"action": "buy", "ticker": "AAPL", "quantity": 2}` is returned as `trade` and the reply reads as a confirmation such as `Order BUY 2 AAPL: executed.`, never raw JSON; fenced JSON is unwrapped; malformed JSON returns `trade=None`, `watchlist_actions=[]`, and the text with fences removed; valid trade blocks are returned unchanged.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/llm/parser.py`. The phase gate above is the authoritative check.

### fin-6jx: finally/backend/app/llm/chat_service.py
- Scope: `async def handle_chat(repo, cache, message)` runs one turn: load portfolio and live prices, load history, build messages, call `call_llm`, parse with `parse_llm_reply`, auto-execute trades through `execute_trade` and watchlist changes through the repository, persist user and assistant messages with executed actions JSON.
- Architecture: planned file layout, LLM assistant component, and SPEC llm-assistant section 2 (chat execution flow).
- Interfaces: `async def handle_chat(repo, cache, message: str) -> dict` returning `{"message": str, "actions": list[dict]}`.
- Depends on: finally/backend/app/llm/client.py, finally/backend/app/llm/prompts.py, finally/backend/app/llm/parser.py
- Consumed by: finally/backend/app/api/routes_chat.py, finally/backend/tests/test_llm.py
- Acceptance: live watchlist prices and portfolio context from the cache and repository are passed to `build_messages`; a trade that fails validation (insufficient cash or overselling) is reported in the reply text and leaves cash and positions unchanged; a duplicate watchlist add, or removal of a ticker not on the watchlist, is reported without duplicate rows or other state changes; user and assistant messages are stored in `chat_messages` with the executed actions JSON.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/llm/chat_service.py`. The phase gate above is the authoritative check.

### fin-3nv: finally/backend/app/api/routes_chat.py
- Scope: `POST /api/chat` accepts `{message}` and returns the complete JSON response from `handle_chat`.
- Architecture: HTTP route table (verbatim SPEC route) and planned file layout.
- Interfaces: `POST /api/chat` (verbatim route from SPEC).
- Depends on: finally/backend/app/llm/chat_service.py
- Consumed by: finally/backend/tests/test_llm.py, finally/frontend/components/ChatAssistant.tsx
- Acceptance: a body missing `message` returns 422; a valid body returns 200 with `message` (clean text, no raw JSON) and an `actions` array; executed trades appear in `actions`.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/api/routes_chat.py`. The phase gate above is the authoritative check.

### fin-94f: finally/backend/tests/test_llm.py
- Scope: tests for the LLM path under `LLM_MOCK=true`, covering prompt context, parser, chat service, client fallback, and the chat route.
- Architecture: unit test list (LLM tests) and testing-and-e2e spec.
- Interfaces: none (test module).
- Depends on: finally/backend/app/llm/chat_service.py, finally/backend/app/api/routes_chat.py
- Consumed by: phase verify gate.
- Acceptance: a prompt built with watchlist prices contains `TICKER ($price)` lines and portfolio cash; the parser output has no raw JSON for multi-key, action-shaped, and malformed inputs; with LiteLLM forced to raise, `call_llm` falls back to the direct HTTP path; a trade request yields an executed trade reflected in the response; a validation error is surfaced cleanly; a duplicate watchlist add creates no duplicate rows; user and assistant messages persist with actions JSON.
- Verify (phase gate): `cd fin/mayor/rig && (cd finally/backend && LLM_MOCK=true uv run pytest tests/test_llm.py -q)`

### fin-dsp: finally/frontend/components/ChatAssistant.tsx
- Scope: chat panel that posts to `POST /api/chat`, sanitizes replies, and renders assistant text and `✓ Trade Fill` badges for executed trades.
- Architecture: planned file layout, frontend-ui spec, and SPEC llm-assistant section 5 (frontend sanitization).
- Interfaces: default-exported React component `ChatAssistant`.
- Depends on: finally/backend/app/api/routes_chat.py
- Consumed by: finally/frontend/components/ChatAssistant.test.tsx, finally/test/pages/chat.page.ts
- Acceptance: submitting a message calls `POST /api/chat`; a loading state shows while the request is pending; stringified JSON in a reply is unwrapped and raw `{...}` blocks never render in chat bubbles; each executed action shows a `✓ Trade Fill` badge.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/frontend/components/ChatAssistant.tsx`. The phase gate above is the authoritative check.

### fin-byu: finally/frontend/components/ChatAssistant.test.tsx
- Scope: component tests for ChatAssistant with a mocked chat endpoint.
- Architecture: unit test list (frontend ChatAssistant tests: sanitization and loading state).
- Interfaces: none (test module).
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: phase verify gate.
- Acceptance: the input is rendered; a submitted message appears in the transcript; a stringified JSON reply renders as plain text with no braces; the loading state shows while pending; an executed action is listed with its badge.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/frontend/components/ChatAssistant.test.tsx`. The phase gate above (including `(cd finally/frontend && npm run build)`) is the authoritative check.

### fin-c3t: finally/test/pages/chat.page.ts
- Scope: Playwright page object for the chat panel (send message, read last reply).
- Architecture: E2E page objects and testing-and-e2e spec.
- Interfaces: page object class with send and read-reply methods.
- Depends on: finally/frontend/components/ChatAssistant.tsx
- Consumed by: finally/test/specs/chat.spec.ts
- Acceptance: the page object locates the input and submit control from ChatAssistant.tsx and returns the latest assistant text.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/test/pages/chat.page.ts`. The phase gate above is the authoritative check.

### fin-1rp: finally/backend/app/llm/client.py
- Scope: `async def call_llm(messages) -> str` using LiteLLM, falling back to a direct OpenRouter HTTP POST on failure or timeout, and returning deterministic text when `LLM_MOCK=true`.
- Architecture: planned file layout, LLM provider section of SPEC llm-assistant (sections 1 and 1 fallback).
- Interfaces: `async def call_llm(messages) -> str`.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `LLM_MOCK=true` returns deterministic text without network access; a LiteLLM exception or timeout triggers the direct HTTP fallback using `OPENROUTER_API_KEY`.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/llm/client.py`. The phase gate above is the authoritative check.

### fin-bim: finally/backend/app/llm/__init__.py
- Scope: package marker for the LLM modules used by the API layer.
- Architecture: planned file layout (backend LLM package).
- Interfaces: package import surface.
- Depends on: <none>
- Consumed by: finally/backend/app/llm/chat_service.py
- Acceptance: `import app.llm` succeeds.
- Verify (per-bead): `cd fin/mayor/rig && test -f finally/backend/app/llm/__init__.py`. The phase gate above is the authoritative check.

## LLM module contracts (authoritative for this phase)

Architecture.md does not define these symbols, so this section is the phase contract. Every bead above implements exactly these signatures.

- `finally/backend/app/llm/prompts.py`: `SYSTEM_PROMPT: str` (identity line "FinAlly, an AI trading assistant"; analyze portfolio risk and P&L, use live prices, manage the watchlist, stay concise, reply with valid structured JSON). `def build_messages(history: list[dict], user_message: str, watchlist_prices: dict[str, float], portfolio: dict) -> list[dict]` returns one system message (SYSTEM_PROMPT plus a context block listing each watchlist ticker as `TICKER ($price)` with two decimals, cash, total value, and per-position quantity, average cost, current price, unrealized P&L), then history in order, then the user message.
- `finally/backend/app/llm/parser.py`: `@dataclass class ParsedReply` with `reply: str`, `trade: dict | None` (keys `ticker`, `side`, `quantity`), `watchlist_actions: list[dict]`. `def parse_llm_reply(raw: str) -> ParsedReply` is the only parser entry point; it reads reply keys `reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`, strips code fences, and never returns raw JSON in `reply`.
- `finally/backend/app/llm/chat_service.py`: `async def handle_chat(repo, cache, message: str) -> dict` returns `{"message": str, "actions": list[dict]}`.
- `finally/backend/app/llm/client.py`: `async def call_llm(messages) -> str` tries LiteLLM first, falls back to a direct OpenRouter HTTP POST on exception or timeout, and returns deterministic text when `LLM_MOCK=true`.

## Future considerations
- Phase-level verify in SPEC/architecture is the exit gate and is out of scope for per-bead closure.
- Architecture.md has no ParsedReply or build_messages section; a later architecture amendment should record these contracts.
