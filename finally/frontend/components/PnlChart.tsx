"use client";

import { useEffect, useState } from "react";

export interface PnlPoint {
  timestamp: string;
  total_value: number;
}

export interface PnlChartProps {
  /** Optional externally supplied history; when omitted the component polls GET /api/portfolio/history. */
  points?: PnlPoint[];
  /** Polling interval in milliseconds when self-fetching. */
  refreshIntervalMs?: number;
  width?: number;
  height?: number;
}

export default function PnlChart({
  points,
  refreshIntervalMs = 5000,
  width = 480,
  height = 160,
}: PnlChartProps) {
  const [history, setHistory] = useState<PnlPoint[]>(points ?? []);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (points) {
      setHistory(points);
      return;
    }

    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch("/api/portfolio/history");
        if (!res.ok) {
          if (!cancelled) setError(`Failed to load portfolio history (HTTP ${res.status})`);
          return;
        }
        const json = (await res.json()) as PnlPoint[] | { snapshots: PnlPoint[] };
        const series = Array.isArray(json)
          ? json
          : Array.isArray(json?.snapshots)
            ? json.snapshots
            : [];
        if (!cancelled) {
          setError(null);
          setHistory(series);
        }
      } catch {
        // keep last known series, but surface the failure to the user
        if (!cancelled) setError("Network error loading portfolio history");
      }
    };

    load();
    const timer = setInterval(load, refreshIntervalMs);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [points, refreshIntervalMs]);

  const values = history.map((p) => p.total_value);
  const min = values.length ? Math.min(...values) : 0;
  const max = values.length ? Math.max(...values) : 0;
  const span = max - min || 1;
  const stepX = values.length > 1 ? width / (values.length - 1) : 0;

  const path = values
    .map((v, i) => {
      const x = i * stepX;
      const y = height - ((v - min) / span) * height;
      return `${i === 0 ? "M" : "L"}${x.toFixed(2)},${y.toFixed(2)}`;
    })
    .join(" ");

  const last = values.length ? values[values.length - 1] : 0;
  const first = values.length ? values[0] : 0;
  const strokeClass = last >= first ? "text-emerald-400" : "text-red-400";

  return (
    <section
      data-testid="pnl-chart"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4"
    >
      <h2 className="text-sm font-semibold text-slate-200 mb-3">Portfolio Value</h2>
      {error && (
        <p data-testid="pnl-chart-error" role="alert" className="text-xs text-red-400 mb-2">
          {error}
        </p>
      )}
      {values.length === 0 ? (
        <p data-testid="pnl-chart-empty" className="text-xs text-slate-400">
          No history yet.
        </p>
      ) : (
        <svg
          data-testid="pnl-chart-svg"
          viewBox={`0 0 ${width} ${height}`}
          width="100%"
          height={height}
          preserveAspectRatio="none"
          className={strokeClass}
          role="img"
          aria-label="Portfolio value over time"
        >
          {values.length === 1 ? (
            <circle
              data-testid="pnl-chart-point"
              cx={width / 2}
              cy={height / 2}
              r={4}
              fill="currentColor"
            />
          ) : (
            <path d={path} fill="none" stroke="currentColor" strokeWidth={2} />
          )}
        </svg>
      )}
    </section>
  );
}