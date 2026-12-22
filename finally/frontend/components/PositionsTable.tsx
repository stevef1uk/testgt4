"use client";

import { useEffect, useState } from "react";

export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealized_pnl: number;
}

export interface PositionsTableProps {
  /** Optional externally supplied positions; when omitted the component polls GET /api/portfolio. */
  positions?: Position[];
  /** Polling interval in milliseconds when self-fetching. */
  refreshIntervalMs?: number;
}

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function formatPercentChange(avgCost: number, currentPrice: number): string {
  if (!avgCost) return "0.00%";
  const pct = ((currentPrice - avgCost) / avgCost) * 100;
  const sign = pct > 0 ? "+" : pct < 0 ? "-" : "";
  return `${sign}${Math.abs(pct).toFixed(2)}%`;
}

function formatSignedCurrency(value: number): string {
  const formatted = currency.format(Math.abs(value));
  if (value > 0) return `+${formatted}`;
  if (value < 0) return `-${formatted}`;
  return formatted;
}

export default function PositionsTable({
  positions,
  refreshIntervalMs = 5000,
}: PositionsTableProps) {
  const [rows, setRows] = useState<Position[]>(positions ?? []);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (positions) {
      setRows(positions);
      return;
    }

    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch("/api/portfolio");
        if (!res.ok) {
          if (!cancelled) setError(`Failed to load positions (HTTP ${res.status})`);
          return;
        }
        const json = (await res.json()) as { positions?: Position[] };
        if (!cancelled) {
          setError(null);
          setRows(json.positions ?? []);
        }
      } catch {
        // keep last known live values, but surface the failure to the user
        if (!cancelled) setError("Network error loading positions");
      }
    };

    load();
    const timer = setInterval(load, refreshIntervalMs);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [positions, refreshIntervalMs]);

  return (
    <section
      data-testid="positions-table"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4"
    >
      <h2 className="text-sm font-semibold text-slate-200 mb-3">Positions</h2>
      {error && (
        <p data-testid="positions-error" role="alert" className="text-xs text-red-400 mb-2">
          {error}
        </p>
      )}
      {rows.length === 0 ? (
        <p data-testid="positions-empty" className="text-xs text-slate-400">
          No open positions.
        </p>
      ) : (
        <table className="w-full text-sm text-slate-100">
          <thead className="text-xs uppercase text-slate-400">
            <tr>
              <th className="text-left py-1">Ticker</th>
              <th className="text-right py-1">Qty</th>
              <th className="text-right py-1">Avg Cost</th>
              <th className="text-right py-1">Price</th>
              <th className="text-right py-1">Unrealized P&amp;L</th>
              <th className="text-right py-1">% Chg</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((p) => {
              const pnlClass =
                p.unrealized_pnl > 0
                  ? "text-emerald-400"
                  : p.unrealized_pnl < 0
                    ? "text-red-400"
                    : "text-slate-300";
              return (
                <tr key={p.ticker} data-testid={`position-row-${p.ticker}`} className="border-t border-slate-800">
                  <td className="py-1 font-semibold">{p.ticker}</td>
                  <td className="py-1 text-right">{p.quantity}</td>
                  <td className="py-1 text-right">{currency.format(p.avg_cost)}</td>
                  <td className="py-1 text-right">{currency.format(p.current_price)}</td>
                  <td className={`py-1 text-right font-semibold ${pnlClass}`}>
                    {formatSignedCurrency(p.unrealized_pnl)}
                  </td>
                  <td className={`py-1 text-right ${pnlClass}`} data-testid={`position-pct-${p.ticker}`}>
                    {formatPercentChange(p.avg_cost, p.current_price)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}