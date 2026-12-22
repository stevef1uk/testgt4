"use client";

import { FormEvent, useEffect, useState } from "react";

export type TradeSide = "buy" | "sell";

export interface TradingPanelProps {
  /** Pre-filled ticker symbol (optional). */
  defaultTicker?: string;
  /** Called after a trade request succeeds so parents can refresh portfolio views. */
  onTraded?: () => void;
}

export default function TradingPanel({ defaultTicker = "", onTraded }: TradingPanelProps) {
  const [ticker, setTicker] = useState(defaultTicker);
  const [quantity, setQuantity] = useState("1");
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Keep the ticker input in sync when a watchlist selection changes the default.
  useEffect(() => {
    if (defaultTicker) setTicker(defaultTicker);
  }, [defaultTicker]);

  async function submit(side: TradeSide, e: FormEvent) {
    e.preventDefault();
    const qty = Number(quantity);
    const symbol = ticker.trim().toUpperCase();
    if (!symbol || !Number.isFinite(qty) || qty <= 0) {
      setStatus("Enter a ticker and a positive quantity.");
      return;
    }
    setBusy(true);
    setStatus(null);
    try {
      const res = await fetch("/api/portfolio/trade", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker: symbol, quantity: qty, side }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setStatus(body.detail ?? `Trade failed (${res.status})`);
      } else {
        setStatus(`${side === "buy" ? "Bought" : "Sold"} ${qty} ${symbol}`);
        onTraded?.();
      }
    } catch {
      setStatus("Network error — trade not submitted.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      data-testid="trading-panel"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 flex flex-col gap-3"
      onSubmit={(e) => e.preventDefault()}
    >
      <h2 className="text-sm font-semibold text-slate-200">Trade</h2>
      <label className="flex flex-col gap-1 text-xs text-slate-400">
        Ticker
        <input
          data-testid="trade-ticker"
          className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100 uppercase"
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="AAPL"
        />
      </label>
      <label className="flex flex-col gap-1 text-xs text-slate-400">
        Quantity
        <input
          data-testid="trade-quantity"
          type="number"
          min="0"
          step="any"
          className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-slate-100"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
        />
      </label>
      <div className="flex gap-1" data-testid="trade-quick-select">
        {[1, 5, 10, 50].map((q) => (
          <button
            key={q}
            type="button"
            data-testid={`trade-qty-${q}`}
            onClick={() => setQuantity(String(q))}
            className="flex-1 rounded border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2 py-1 text-xs text-slate-200"
          >
            {q}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <button
          type="button"
          data-testid="trade-buy"
          disabled={busy}
          onClick={(e) => submit("buy", e)}
          className="flex-1 rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-3 py-1.5 text-sm font-semibold text-white"
        >
          Buy
        </button>
        <button
          type="button"
          data-testid="trade-sell"
          disabled={busy}
          onClick={(e) => submit("sell", e)}
          className="flex-1 rounded bg-red-600 hover:bg-red-500 disabled:opacity-50 px-3 py-1.5 text-sm font-semibold text-white"
        >
          Sell
        </button>
      </div>
      {status && (
        <p data-testid="trade-status" className="text-xs text-slate-300" role="status">
          {status}
        </p>
      )}
    </form>
  );
}