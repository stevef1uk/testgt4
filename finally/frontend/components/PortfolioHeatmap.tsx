"use client";

import { useEffect, useState } from "react";

export interface HeatmapPosition {
  ticker: string;
  weight: number;
  unrealized_pnl: number;
}

export interface PortfolioHeatmapProps {
  /** Optional externally supplied positions; when omitted the component polls GET /api/portfolio. */
  positions?: HeatmapPosition[];
  /** Polling interval in milliseconds when self-fetching. */
  refreshIntervalMs?: number;
}

function tileClass(pnl: number): string {
  if (pnl > 0) return "bg-emerald-600/60 text-emerald-50";
  if (pnl < 0) return "bg-red-600/60 text-red-50";
  return "bg-slate-700/60 text-slate-100";
}

export default function PortfolioHeatmap({
  positions,
  refreshIntervalMs = 5000,
}: PortfolioHeatmapProps) {
  const [rows, setRows] = useState<HeatmapPosition[]>(positions ?? []);

  useEffect(() => {
    if (positions) {
      setRows(positions);
      return;
    }

    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch("/api/portfolio");
        if (!res.ok) return;
        const json = (await res.json()) as { positions?: HeatmapPosition[] };
        if (!cancelled) setRows(json.positions ?? []);
      } catch {
        // keep last known values on transient network errors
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
      data-testid="portfolio-heatmap"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4"
    >
      <h2 className="text-sm font-semibold text-slate-200 mb-3">Allocation</h2>
      {rows.length === 0 ? (
        <p data-testid="heatmap-empty" className="text-xs text-slate-400">
          No positions to map.
        </p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {rows.map((p) => (
            <div
              key={p.ticker}
              data-testid={`heatmap-tile-${p.ticker}`}
              className={`rounded px-3 py-2 text-xs font-semibold ${tileClass(p.unrealized_pnl)}`}
              style={{ flexBasis: `${Math.max(p.weight * 100, 8)}%`, flexGrow: 1 }}
            >
              <div>{p.ticker}</div>
              <div className="font-normal">{(p.weight * 100).toFixed(1)}%</div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}