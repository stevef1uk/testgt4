"use client";

import { useCallback, useEffect, useState } from "react";
import ChatAssistant from "../components/ChatAssistant";
import { Header } from "../components/Header";
import { MarketOverview } from "../components/MarketOverview";
import PnlChart from "../components/PnlChart";
import PortfolioHeatmap from "../components/PortfolioHeatmap";
import PortfolioSummary from "../components/PortfolioSummary";
import PositionsTable from "../components/PositionsTable";
import { PriceChart } from "../components/PriceChart";
import { Sidebar } from "../components/Sidebar";
import TradingPanel from "../components/TradingPanel";
import { Watchlist, type WatchlistRow } from "../components/Watchlist";

type ConnectionStatus = "connecting" | "connected" | "error";

interface HealthResponse {
  status?: string;
}

const STARTING_CASH = 10000;

interface WatchlistApiItem {
  ticker: string;
  price: number;
  change: number;
  change_percent: number;
}

function toWatchlistRow(item: WatchlistApiItem): WatchlistRow {
  const direction: WatchlistRow["direction"] =
    item.change > 0 ? "up" : item.change < 0 ? "down" : "flat";
  return {
    ticker: item.ticker,
    price: item.price,
    change: item.change,
    change_percent: item.change_percent,
    direction,
  };
}

export default function Home() {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [watchlist, setWatchlist] = useState<WatchlistRow[]>([]);
  const [portfolioRefreshKey, setPortfolioRefreshKey] = useState(0);

  const loadWatchlist = useCallback(async (): Promise<void> => {
    try {
      const response = await fetch("/api/watchlist", { cache: "no-store" });
      if (!response.ok) return;
      const items = (await response.json()) as WatchlistApiItem[];
      setWatchlist(items.map(toWatchlistRow));
    } catch {
      // Connection status already reports backend failures.
    }
  }, []);

  useEffect(() => {
    void loadWatchlist();
    const timer = setInterval(() => void loadWatchlist(), 1000);
    return () => {
      clearInterval(timer);
    };
  }, [loadWatchlist]);

  const addTicker = useCallback(
    async (ticker: string): Promise<void> => {
      await fetch("/api/watchlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker }),
      });
      await loadWatchlist();
    },
    [loadWatchlist],
  );

  const removeTicker = useCallback(
    async (ticker: string): Promise<void> => {
      await fetch(`/api/watchlist/${ticker}`, { method: "DELETE" });
      await loadWatchlist();
    },
    [loadWatchlist],
  );

  const checkHealth = useCallback(async (): Promise<void> => {
    setStatus("connecting");
    try {
      const response = await fetch("/api/health", {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (!response.ok) {
        setStatus("error");
        return;
      }
      const payload = (await response.json()) as HealthResponse;
      setStatus(payload.status === "ok" ? "connected" : "error");
    } catch {
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

  return (
    <main className="min-h-screen bg-[#0d1117] text-slate-200">
      <Header
        totalValue={STARTING_CASH}
        cashBalance={STARTING_CASH}
        connected={status === "connected"}
      />

      <section aria-label="Account summary" className="p-4">
        <h2 className="text-base font-semibold">Account summary</h2>
        <p>
          Cash: <strong>$10,000</strong>
        </p>
      </section>

      <section aria-label="Backend connection status" className="px-4">
        <p>
          <span aria-hidden="true">●</span> Backend connection: {status}
        </p>
        <button
          type="button"
          onClick={() => void checkHealth()}
          aria-label="Check backend connection"
        >
          Check connection
        </button>
      </section>

      <div className="grid grid-cols-1 gap-4 p-4 lg:grid-cols-[320px_1fr]">
        <Sidebar title="Watchlist">
          <Watchlist
            rows={watchlist}
            selectedTicker={selectedTicker}
            onSelect={setSelectedTicker}
            onAdd={addTicker}
            onRemove={removeTicker}
          />
        </Sidebar>

        <div className="flex flex-col gap-4">
          <MarketOverview
            quotes={watchlist}
            selectedTicker={selectedTicker}
            onSelect={setSelectedTicker}
          />
          <PriceChart ticker={selectedTicker} points={[]} />
          <PortfolioSummary key={`summary-${portfolioRefreshKey}`} />
          <PositionsTable key={`positions-${portfolioRefreshKey}`} />
          <PortfolioHeatmap key={`heatmap-${portfolioRefreshKey}`} />
          <PnlChart key={`pnl-${portfolioRefreshKey}`} />
          <TradingPanel
            defaultTicker={selectedTicker ?? ""}
            onTraded={() => {
              setPortfolioRefreshKey((k) => k + 1);
              void loadWatchlist();
            }}
          />
          <ChatAssistant />
        </div>
      </div>
      <footer className="px-4 pb-4 text-xs text-slate-500">
        FinAlly · simulated trading dashboard
      </footer>
    </main>
  );
}