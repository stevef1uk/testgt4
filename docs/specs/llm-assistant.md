# FinAlly — AI Trading Assistant (LLM Integration) Specification

This document specifies the LLM client, prompt construction, structured output parsing, auto-execution, and mock/fallback behavior for **FinAlly**. It is linked from [SPEC.md](../../SPEC.md).

## 1. Provider & Model

- Uses LiteLLM via OpenRouter targeting `openrouter/openai/gpt-oss-120b` with Cerebras as the inference provider (using `OPENROUTER_API_KEY` from `.env` or caller environment).
- Uses **Structured Outputs** to interpret results reliably.
- **Direct HTTP Fallback**: If a LiteLLM call fails or times out, `finally/backend/app/llm/client.py` automatically falls back to a direct HTTP POST to OpenRouter using the configured API key.
- **Mock Mode (`LLM_MOCK=true`)**: Returns deterministic mock responses instead of calling OpenRouter — enabling fast, free, reproducible E2E tests and CI runs without an API key.

## 2. Chat Execution Flow (`finally/backend/app/llm/chat_service.py`)

When `POST /api/chat` receives a message, the backend:

1. Loads the user's current portfolio context: cash balance, current positions (quantity, avg cost, current price, unrealized P&L), total portfolio value, and watchlist tickers paired with their **real-time live prices** (e.g., `AAPL ($190.50)`).
2. Loads recent conversation history from `chat_messages`.
3. Builds the prompt (system message + live portfolio/market context + history + user message) via `finally/backend/app/llm/prompts.py`.
4. Calls the LLM via `client.py`.
5. Parses the structured JSON response via the resilient multi-key parser (`parser.py`).
6. Auto-executes any trades or watchlist changes specified in the response, updating portfolio balances immediately.
7. Persists both user and assistant messages (with executed `actions` JSON) in `chat_messages`.
8. Returns the complete JSON response to the frontend (no token-by-token streaming; Cerebras/OpenRouter inference is fast enough that a loading indicator suffices).

## 3. Live Price Context Requirement

The market context passed to the LLM MUST contain real-time ticker prices for all watchlist symbols (e.g., `AAPL ($190.50)`). Without current market prices embedded in the prompt context, the LLM cannot accurately value assets or validate trade sizing.

## 4. Structured Output Schema

```json
{
  "reply": "Your conversational response to the user",
  "trade": {
    "ticker": "AAPL",
    "side": "buy",
    "quantity": 10
  }
}
```

- `reply` (or `message`): Conversational text shown to the user.
- `trade` (optional / `null`): Trade to auto-execute (`ticker`, `side`, `quantity`), validated through the standard portfolio engine.
- Watchlist actions (add/remove ticker) may also be returned and executed automatically.

## 5. Resilient Parser & Frontend Sanitization Rule

- **Backend Parser (`finally/backend/app/llm/parser.py`)**: MUST inspect multiple response keys (`reply`, `response`, `message`, `content`, `action`, `error`, `suggestion`). If an action JSON is returned (e.g. `{"action": "buy", "ticker": "AAPL", "quantity": 2}`), the parser extracts the trade, executes it, and formats a human-readable confirmation string (e.g. `Order BUY 2 AAPL: executed.`) instead of returning raw JSON.
- **Frontend Sanitization (`finally/frontend/components/ChatAssistant.tsx`)**: MUST sanitize and unwrap any stringified JSON payloads before rendering. Raw JSON blocks (`{...}`) MUST NEVER appear in chat bubbles.

## 6. Auto-Execution & System Prompt Guidance

- Trades specified by the LLM execute automatically with no confirmation dialog (simulated virtual money).
- If a trade fails validation (e.g., insufficient cash or selling more than owned), the validation error is surfaced cleanly in the response.
- System prompt frames the model as **"FinAlly, an AI trading assistant"** that analyzes portfolio composition, risk concentration, and P&L; suggests and executes trades using live context prices; manages the watchlist; stays concise and data-driven; and always responds with valid structured JSON.
