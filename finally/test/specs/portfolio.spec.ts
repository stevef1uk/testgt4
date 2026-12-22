import { test, expect } from "@playwright/test";
import { PortfolioPage } from "../pages/portfolio.page";

test.describe("Portfolio summary", () => {
  test("shows cash, total value and unrealized P&L on a fresh seed", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await expect(portfolio.summary).toBeVisible();
    // Runs first in this file: the seed is reset per test file, so this is the only
    // point where the portfolio is guaranteed to be untraded.
    await expect(portfolio.totalValue).toHaveText("$10,000.00");
    await expect(portfolio.cash).toHaveText(/^\$[\d,]+\.\d{2}$/);
    await expect(portfolio.totalValue).toHaveText(/^\$[\d,]+\.\d{2}$/);
    await expect(portfolio.unrealizedPnl).toHaveText(/^[+\-]?\$[\d,]+\.\d{2}$/);
  });

  test("unrealized P&L is tinted by sign", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    const value = (await portfolio.unrealizedPnl.textContent()) ?? "";
    const cls = (await portfolio.unrealizedPnl.getAttribute("class")) ?? "";
    if (value.startsWith("+")) expect(cls).toContain("text-emerald-400");
    else if (value.startsWith("-")) expect(cls).toContain("text-red-400");
    else expect(cls).toContain("text-slate-300");
  });

  test("portfolio figures update after a buy", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    const before = await portfolio.cash.textContent();
    await portfolio.buy("AAPL", 1);
    await expect(portfolio.cash).not.toHaveText(before ?? "");
    await expect(portfolio.positions.getByText("AAPL")).toBeVisible();
  });

  test("buying AAPL shows ticker, quantity and average cost in the positions table", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await portfolio.buy("AAPL", 1);
    const row = portfolio.positions.getByRole("row").filter({ hasText: "AAPL" });
    await expect(row).toBeVisible();
    await expect(row).toContainText("AAPL");
    await expect(row).toContainText("1");
    await expect(row).toContainText(/\$[\d,]+\.\d{2}/);
  });

  test("heatmap renders at least one rectangle after a buy", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    const heatmap = portfolio.heatmap;
    await portfolio.buy("AAPL", 1);
    await expect(heatmap).toBeVisible();
    const tile = page.getByTestId("heatmap-tile-AAPL");
    await expect(tile).toBeVisible();
    await expect(heatmap).toContainText("AAPL");
    await expect(heatmap).toContainText(/\d+(\.\d+)?%/);
  });

  test("P&L chart renders data points after at least two trades", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await portfolio.buy("AAPL", 1);
    await portfolio.buy("MSFT", 1);
    await expect(portfolio.pnlChart).toBeVisible();
    await expect(page.getByTestId("pnl-chart-empty")).toHaveCount(0);
  });
});