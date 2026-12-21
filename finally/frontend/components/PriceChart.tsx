import React from "react";

export interface PricePoint {
  time: number;
  price: number;
}

export interface PriceChartProps {
  ticker: string | null;
  points: PricePoint[];
  width?: number;
  height?: number;
}

export function PriceChart({ ticker, points, width = 480, height = 200 }: PriceChartProps) {
  if (!ticker) {
    return (
      <div data-testid="price-chart" className="p-4 text-sm text-gray-500">
        Select a ticker to view its price history.
      </div>
    );
  }

  const padding = 8;
  const prices = points.map((p) => p.price);
  const min = prices.length ? Math.min(...prices) : 0;
  const max = prices.length ? Math.max(...prices) : 0;
  const span = max - min || 1;
  const stepX = points.length > 1 ? (width - padding * 2) / (points.length - 1) : 0;

  const path = points
    .map((p, i) => {
      const x = padding + i * stepX;
      const y = padding + (height - padding * 2) * (1 - (p.price - min) / span);
      return `${i === 0 ? "M" : "L"}${x.toFixed(2)},${y.toFixed(2)}`;
    })
    .join(" ");

  const last = prices.length ? prices[prices.length - 1] : null;

  return (
    <div data-testid="price-chart" className="flex flex-col gap-1 p-2">
      <div className="flex items-baseline justify-between font-mono text-sm">
        <span className="font-semibold text-gray-100">{ticker}</span>
        {last !== null && <span className="text-gray-300">{last.toFixed(2)}</span>}
      </div>
      <svg
        role="img"
        aria-label={`${ticker} price chart`}
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        height={height}
        preserveAspectRatio="none"
      >
        {points.length > 1 && (
          <path d={path} fill="none" stroke="#ecad0a" strokeWidth={2} />
        )}
      </svg>
    </div>
  );
}

export default PriceChart;