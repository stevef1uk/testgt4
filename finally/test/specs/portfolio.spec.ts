import { test, expect } from "@playwright/test";
import { PortfolioPage } from "../pages/portfolio.page";

test.describe("Portfolio summary", () => {
  test("shows cash, total value and unrealized P&L on a fresh seed", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await expect(portfolio.summary).toBeVisible();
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
});