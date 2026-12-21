import React from "react";

export interface HeaderProps {
  totalValue: number;
  cashBalance: number;
  connected: boolean;
}

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

export function Header({ totalValue, cashBalance, connected }: HeaderProps) {
  return (
    <header
      data-testid="header"
      className="flex items-center justify-between border-b border-gray-800 bg-gray-900 px-6 py-3 text-gray-100"
    >
      <div className="text-lg font-semibold tracking-wide">FinAlly</div>
      <div className="flex items-center gap-6 text-sm">
        <div>
          <span className="text-gray-400">Portfolio </span>
          <span data-testid="total-value" className="font-mono">
            {currency.format(totalValue)}
          </span>
        </div>
        <div>
          <span className="text-gray-400">Cash </span>
          <span data-testid="cash-balance" className="font-mono">
            {currency.format(cashBalance)}
          </span>
        </div>
        <div
          data-testid="connection-status"
          className={connected ? "text-green-400" : "text-red-400"}
          title={connected ? "Live prices connected" : "Live prices disconnected"}
        >
          {connected ? "● Live" : "● Offline"}
        </div>
      </div>
    </header>
  );
}

export default Header;