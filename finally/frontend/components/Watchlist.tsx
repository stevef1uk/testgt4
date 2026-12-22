import React, { useEffect, useRef, useState } from "react";

export interface WatchlistRow {
  ticker: string;
  price: number;
  change: number;
  change_percent: number;
  direction: "up" | "down" | "flat";
}

export interface WatchlistProps {
  rows: WatchlistRow[];
  selectedTicker?: string | null;
  onSelect?: (ticker: string) => void;
  onAdd?: (ticker: string) => void | Promise<void>;
  onRemove?: (ticker: string) => void | Promise<void>;
}

const priceFormat = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function directionClass(direction: WatchlistRow["direction"]): string {
  if (direction === "up") return "text-green-400";
  if (direction === "down") return "text-red-400";
  return "text-gray-300";
}

function sparkPoints(values: number[]): string {
  if (values.length < 2) return "0,10 60,10";
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  return values
    .map((v, i) => `${((i * 60) / (values.length - 1)).toFixed(2)},${(18 - ((v - min) / span) * 16 + 1).toFixed(2)}`)
    .join(" ");
}

export function Watchlist({ rows, selectedTicker, onSelect, onAdd, onRemove }: WatchlistProps) {
  const [draft, setDraft] = useState("");
  const [flash, setFlash] = useState<Record<string, "up" | "down">>({});
  const prevPrices = useRef<Record<string, number>>({});
  const history = useRef<Record<string, number[]>>({});

  useEffect(() => {
    const nextFlash: Record<string, "up" | "down"> = {};
    for (const row of rows) {
      const prev = prevPrices.current[row.ticker];
      if (prev !== undefined && prev !== row.price) {
        nextFlash[row.ticker] = row.price > prev ? "up" : "down";
      }
      prevPrices.current[row.ticker] = row.price;
      const h = history.current[row.ticker] ?? [];
      history.current[row.ticker] = [...h, row.price].slice(-30);
    }
    if (Object.keys(nextFlash).length > 0) {
      setFlash((f) => ({ ...f, ...nextFlash }));
    }
  }, [rows]);

  useEffect(() => {
    if (Object.keys(flash).length === 0) return;
    const timer = setTimeout(() => setFlash({}), 1000);
    return () => clearTimeout(timer);
  }, [flash]);

  const submit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const ticker = draft.trim().toUpperCase();
    if (!ticker) return;
    void onAdd?.(ticker);
    setDraft("");
  };

  return (
    <div aria-label="Watchlist" data-testid="watchlist" className="flex flex-col gap-2 p-2">
      <form onSubmit={submit} className="flex gap-2">
        <input
          aria-label="Add ticker"
          data-testid="watchlist-input"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Add ticker"
          className="flex-1 rounded border border-gray-700 bg-gray-900 px-2 py-1 font-mono text-sm text-gray-100"
        />
        <button
          type="submit"
          data-testid="watchlist-add"
          className="rounded bg-yellow-600 px-3 py-1 text-sm font-semibold text-gray-900"
        >
          Add
        </button>
      </form>
      <ul className="flex flex-col">
        {rows.map((row) => {
          const selected = row.ticker === selectedTicker;
          return (
            <li
              key={row.ticker}
              data-testid={`watchlist-row-${row.ticker}`}
              className={`flex items-center justify-between px-2 py-1 font-mono text-sm ${
                selected ? "bg-gray-800" : ""
              }`}
            >
              <button
                type="button"
                onClick={() => onSelect?.(row.ticker)}
                className="text-left font-semibold text-gray-100"
              >
                {row.ticker}
              </button>
              <div className="flex items-center gap-3">
                <span
                  data-testid={`watchlist-price-${row.ticker}`}
                  className={`transition-colors duration-700 ${
                    flash[row.ticker] === "up"
                      ? "text-green-400"
                      : flash[row.ticker] === "down"
                        ? "text-red-400"
                        : directionClass(row.direction)
                  }`}
                >
                  {"$" + priceFormat.format(row.price)}
                </span>
                <svg
                  role="img"
                  aria-label={`${row.ticker} sparkline`}
                  width="60"
                  height="20"
                  viewBox="0 0 60 20"
                >
                  <polyline
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={1.5}
                    points={sparkPoints(history.current[row.ticker] ?? [row.price])}
                    className={directionClass(row.direction)}
                  />
                </svg>
                <span className={`text-xs ${directionClass(row.direction)}`}>
                  {row.change_percent.toFixed(2)}%
                </span>
                <button
                  type="button"
                  aria-label={`Remove ${row.ticker}`}
                  data-testid={`watchlist-remove-${row.ticker}`}
                  onClick={() => void onRemove?.(row.ticker)}
                  className="text-gray-500 hover:text-red-400"
                >
                  ×
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export default Watchlist;