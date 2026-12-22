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
  failures?: string[];
};

type ChatAction = {
  type: string;
  ok: boolean;
  ticker?: string;
  side?: string;
  quantity?: number;
  price?: number | null;
  error?: string | null;
};

type ChatResponse = {
  reply: string;
  actions?: ChatAction[];
};

function toFills(actions: ChatAction[] | undefined): TradeFill[] {
  return (actions ?? [])
    .filter((a) => a.type === "trade" && a.ok)
    .map((a) => ({
      ticker: String(a.ticker ?? ""),
      side: String(a.side ?? ""),
      quantity: Number(a.quantity ?? 0),
      price: a.price ?? null,
    }));
}

function toFailures(actions: ChatAction[] | undefined): string[] {
  return (actions ?? [])
    .filter((a) => !a.ok)
    .map((a) => {
      const label = `${String(a.type).toUpperCase()} ${String(a.ticker ?? "").toUpperCase()}`.trim();
      return `Action rejected: ${label}: ${a.error ?? "unknown error"}`;
    });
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
        {
          role: "assistant",
          content: data.reply,
          fills: toFills(data.actions),
          failures: toFailures(data.actions),
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat request failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <section aria-label="AI assistant">
      {messages.length > 0 && (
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
            {m.failures?.map((msg, j) => (
              <span key={`fail-${j}`} role="alert" className="block text-sm text-red-600">
                {msg}
              </span>
            ))}
          </li>
        ))}
      </ul>
      )}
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