"use client";

import { useEffect, useState } from "react";

export interface HeatmapPosition {
  ticker: string;
  quantity: number;
  current_price: number;
  unrealized_pnl: number;
}

export interface PortfolioHeatmapProps {
  /** Optional externally supplied positions; when omitted the component polls GET /api/portfolio. */
  positions?: HeatmapPosition[];
  /** Optional externally supplied cash balance; used together with `positions`. */
  cashBalance?: number;
  /** Polling interval in milliseconds when self-fetching. */
  refreshIntervalMs?: number;
}

interface Tile {
  key: string;
  label: string;
  value: number;
  pnl: number;
  isCash: boolean;
}

/**
 * Builds one tile per held ticker plus a CASH tile. Each tile's value is its
 * market value (quantity * current_price) or the cash balance, and its share of
 * total portfolio value determines its width in the proportional strip.
 */
function buildTiles(positions: HeatmapPosition[], cash: number): Tile[] {
  const tiles: Tile[] = positions.map((p) => ({
    key: p.ticker,
    label: p.ticker,
    value: Math.max(p.quantity * p.current_price, 0),
    pnl: p.unrealized_pnl,
    isCash: false,
  }));
  if (cash > 0) {
    tiles.push({ key: "CASH", label: "CASH", value: cash, pnl: 0, isCash: true });
  }
  return tiles;
}

function stripLayout(tiles: Tile[]) {
  const total = tiles.reduce((s, t) => s + t.value, 0);
  let acc = 0;
  return tiles.map((t) => {
    const frac = total > 0 ? t.value / total : 0;
    const cell = { t, frac, left: acc * 100, width: frac * 100 };
    acc += frac;
    return cell;
  });
}

function tileClass(tile: Tile): string {
  if (tile.isCash) return "bg-slate-600/60 text-slate-100";
  if (tile.pnl > 0) return "bg-emerald-600/60 text-emerald-50";
  if (tile.pnl < 0) return "bg-red-600/60 text-red-50";
  return "bg-slate-700/60 text-slate-100";
}

export default function PortfolioHeatmap({
  positions,
  cashBalance,
  refreshIntervalMs = 5000,
}: PortfolioHeatmapProps) {
  const [tiles, setTiles] = useState<Tile[]>(() =>
    buildTiles(positions ?? [], cashBalance ?? 0),
  );
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (positions) {
      setTiles(buildTiles(positions, cashBalance ?? 0));
      setError(null);
      return;
    }

    let cancelled = false;

    const load = async () => {
      try {
        const res = await fetch("/api/portfolio");
        if (!res.ok) {
          if (!cancelled) setError(`Failed to load allocation (HTTP ${res.status})`);
          return;
        }
        const json = (await res.json()) as {
          cash_balance?: number;
          positions?: HeatmapPosition[];
        };
        if (!cancelled) {
          setTiles(buildTiles(json.positions ?? [], json.cash_balance ?? 0));
          setError(null);
        }
      } catch {
        if (!cancelled) setError("Failed to load allocation (network error)");
      }
    };

    load();
    const timer = setInterval(load, refreshIntervalMs);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [positions, cashBalance, refreshIntervalMs]);

  return (
    <section
      data-testid="portfolio-heatmap"
      className="bg-slate-900/90 border border-slate-800 rounded-xl p-4"
    >
      <h2 className="text-sm font-semibold text-slate-200 mb-3">Allocation</h2>
      {error && (
        <p data-testid="heatmap-error" role="alert" className="text-xs text-red-400 mb-2">
          {error}
        </p>
      )}
      {tiles.length === 0 ? (
        <p data-testid="heatmap-empty" className="text-xs text-slate-400">
          No positions to map.
        </p>
      ) : (
        <div data-testid="heatmap-treemap" className="relative h-40 w-full overflow-hidden rounded">
          {stripLayout(tiles).map(({ t, frac, left, width }) => (
            <div
              key={t.key}
              data-testid={t.isCash ? "heatmap-tile-cash" : `heatmap-tile-${t.label}`}
              className={`absolute top-0 bottom-0 overflow-hidden whitespace-nowrap border border-slate-900 px-2 py-2 text-xs font-semibold ${tileClass(t)}`}
              style={{ left: `${left}%`, width: `${width}%` }}
            >
              <div>{t.label}</div>
              <div className="font-normal">{(frac * 100).toFixed(1)}%</div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}