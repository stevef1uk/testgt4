"use client";

import { useState } from "react";

export type TradeFill = {
  ticker: string;
  side: string;
  quantity: number;
  price: number | null;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  fills?: TradeFill[];
};

type ExecutedAction = {
  type: string;
  result: {
    ok: boolean;
    ticker?: string;
    side?: string;
    quantity?: number;
    price?: number | null;
    error?: string | null;
  };
};

type ChatResponse = {
  reply: string;
  executed?: ExecutedAction[];
};

function toFills(executed: ExecutedAction[] | undefined): TradeFill[] {
  return (executed ?? [])
    .filter((a) => a.type === "trade" && a.result?.ok)
    .map((a) => ({
      ticker: String(a.result.ticker ?? ""),
      side: String(a.result.side ?? ""),
      quantity: Number(a.result.quantity ?? 0),
      price: a.result.price ?? null,
    }));
}

type ChatAssistantProps = {
  apiBase?: string;
};

export default function ChatAssistant({ apiBase = "" }: ChatAssistantProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || pending) return;

    const history = messages;
    setMessages([...history, { role: "user", content: text }]);
    setInput("");
    setPending(true);
    setError(null);

    try {
      const res = await fetch(`${apiBase}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history }),
      });
      if (!res.ok) {
        throw new Error(`Chat request failed (${res.status})`);
      }
      const data: ChatResponse = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply, fills: toFills(data.executed) },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat request failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <section aria-label="AI assistant">
      <ul aria-label="Chat messages">
        {messages.map((m, i) => (
          <li key={i} data-role={m.role}>
            {m.content}
            {m.fills?.map((f, j) => (
              <span key={j} data-testid="trade-fill" className="block text-sm">
                ✓ Trade Fill: {f.side.toUpperCase()} {f.quantity} {f.ticker}
                {f.price != null ? ` @ $${f.price.toFixed(2)}` : ""}
              </span>
            ))}
          </li>
        ))}
      </ul>
      {error && <p role="alert">{error}</p>}
      <form onSubmit={send}>
        <input
          aria-label="Chat message"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={pending}
        />
        <button type="submit" disabled={pending || !input.trim()}>
          Send
        </button>
      </form>
    </section>
  );
}