import React from "react";

export interface MarketQuote {
  ticker: string;
  price: number;
  change: number;
  change_percent: number;
  direction: "up" | "down" | "flat";
}

export interface MarketOverviewProps {
  quotes: MarketQuote[];
  selectedTicker?: string | null;
  onSelect?: (ticker: string) => void;
}

const priceFormat = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function directionClass(direction: MarketQuote["direction"]): string {
  if (direction === "up") return "text-green-400";
  if (direction === "down") return "text-red-400";
  return "text-gray-300";
}

export function MarketOverview({ quotes, selectedTicker, onSelect }: MarketOverviewProps) {
  return (
    <section
      aria-label="Market overview"
      data-testid="market-overview"
      className="grid grid-cols-2 gap-2 p-2 md:grid-cols-4"
    >
      {quotes.map((quote) => {
        const selected = quote.ticker === selectedTicker;
        return (
          <button
            key={quote.ticker}
            type="button"
            data-testid={`market-tile-${quote.ticker}`}
            onClick={() => onSelect?.(quote.ticker)}
            className={`rounded border px-3 py-2 text-left font-mono ${
              selected ? "border-yellow-500 bg-gray-800" : "border-gray-800 bg-gray-900"
            }`}
          >
            <div className="text-sm font-semibold text-gray-100">{quote.ticker}</div>
            <div className={`text-lg ${directionClass(quote.direction)}`}>
              {"$" + priceFormat.format(quote.price)}
            </div>
            <div className={`text-xs ${directionClass(quote.direction)}`}>
              {quote.change >= 0 ? "+" : ""}
              {priceFormat.format(quote.change)} ({quote.change_percent.toFixed(2)}%)
            </div>
          </button>
        );
      })}
    </section>
  );
}

export default MarketOverview;