"use client";

import { useEffect, useState } from "react";

export interface PortfolioData {
  cash_balance: number;
  total_value: number;
  unrealized_pnl: number;
}

export interface PortfolioSummaryProps {
  /** Optional externally supplied portfolio snapshot; when omitted the component polls GET /api/portfolio. */
  portfolio?: PortfolioData;
  /** Polling interval in milliseconds when self-fetching. */
  refreshIntervalMs?: number;
}

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function formatCurrency(value: number): string {
  return currency.format(value);
}

function formatSignedCurrency(value: number): string {
  const formatted = currency.format(Math.abs(value));
  if (value > 0) return `+${formatted}`;
  if (value < 0) return `-${formatted}`;
  return formatted;
}

export default function PortfolioSummary({
  portfolio,
  refreshIntervalMs = 5000,
}: PortfolioSummaryProps) {
  const [data, setData] = useState<PortfolioData | null>(portfolio ?? null);

  useEffect(() => {
    if (portfolio) {
      setData(portfolio);
      return;
    }

    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch("/api/portfolio");
        if (!res.ok) return;
        const json = (await res.json()) as PortfolioData;
        if (!cancelled) setData(json);
      } catch {
        // keep last known live values on transient network errors
      }
    };

    load();
    const timer = setInterval(load, refreshIntervalMs);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [portfolio, refreshIntervalMs]);

  const pnl = data?.unrealized_pnl ?? 0;
  const pnlClass =
    pnl > 0 ? "text-emerald-400" : pnl < 0 ? "text-red-400" : "text-slate-300";

  return (
    <section
      data-testid="portfolio-summary"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 grid grid-cols-3 gap-4"
    >
      <div>
        <p className="text-xs uppercase tracking-wide text-slate-400">Total Value</p>
        <p data-testid="portfolio-total-value" className="text-lg font-semibold text-slate-100">
          {data ? formatCurrency(data.total_value) : "—"}
        </p>
      </div>
      <div>
        <p className="text-xs uppercase tracking-wide text-slate-400">Cash</p>
        <p data-testid="portfolio-cash" className="text-lg font-semibold text-slate-100">
          {data ? formatCurrency(data.cash_balance) : "—"}
        </p>
      </div>
      <div>
        <p className="text-xs uppercase tracking-wide text-slate-400">Unrealized P&amp;L</p>
        <p data-testid="portfolio-unrealized-pnl" className={`text-lg font-semibold ${pnlClass}`}>
          {data ? formatSignedCurrency(pnl) : "—"}
        </p>
      </div>
    </section>
  );
}