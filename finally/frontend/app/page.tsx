"use client";

import { useState } from "react";

interface TradeFormState {
  ticker: string;
  quantity: string;
}

export default function Home() {
  const [cash] = useState<string>("10,000");
  const [status, setStatus] = useState<string>("connecting");
  const [form, setForm] = useState<TradeFormState>({ ticker: "", quantity: "" });
  const [message, setMessage] = useState<string>("");

  function handleSubmit(event: React.FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const qty = Number(form.quantity);
    if (!form.ticker.trim() || !Number.isFinite(qty) || qty <= 0) {
      setMessage("Enter a ticker and a positive quantity.");
      return;
    }
    setMessage(`Queued ${qty} share(s) of ${form.ticker.toUpperCase()}.`);
  }

  function handleRefresh(): void {
    setStatus(status === "connecting" ? "connected" : "connecting");
  }

  return (
    <main>
      <header>
        <h1>FinAlly</h1>
      </header>
      <section aria-label="Account summary">
        <p>
          Cash: <strong>${cash}</strong>
        </p>
      </section>
      <section aria-label="Stream status">
        <p>
          <span aria-hidden="true">●</span> Market stream: {status}
        </p>
        <button type="button" onClick={handleRefresh}>
          Refresh stream status
        </button>
      </section>
      <section aria-label="Quick trade">
        <form onSubmit={handleSubmit}>
          <label>
            Ticker
            <input
              type="text"
              name="ticker"
              value={form.ticker}
              onChange={(e) =>
                setForm({ ...form, ticker: e.target.value })
              }
              aria-label="Ticker symbol"
            />
          </label>
          <label>
            Quantity
            <input
              type="number"
              name="quantity"
              value={form.quantity}
              onChange={(e) =>
                setForm({ ...form, quantity: e.target.value })
              }
              min="1"
            />
          </label>
          <button type="submit">Queue trade</button>
        </form>
        {message ? <p role="status">{message}</p> : null}
      </section>
    </main>
  );
}