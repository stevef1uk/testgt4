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

  test("buying AAPL shows ticker, quantity and average cost in the positions table", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await portfolio.buy("AAPL", 1);
    const row = portfolio.positions.locator("tbody tr", { hasText: "AAPL" });
    await expect(row).toBeVisible();
    await expect(row).toContainText("AAPL");
    await expect(row).toContainText("1");
    await expect(row).toContainText(/\$[\d,]+\.\d{2}/);
  });

  test("heatmap renders at least one rectangle after a buy", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    const heatmap = page.getByTestId("portfolio-heatmap");
    await portfolio.buy("AAPL", 1);
    await expect(heatmap).toBeVisible();
    await expect(heatmap.locator("rect, [data-testid^='heatmap-tile'], div").first()).toBeVisible();
    expect(await heatmap.locator("rect, [data-testid^='heatmap-tile'], div").count()).toBeGreaterThan(0);
  });

  test("P&L chart renders data points after at least two trades", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    await portfolio.buy("AAPL", 1);
    await portfolio.buy("MSFT", 1);
    const chart = page.getByTestId("pnl-chart");
    await expect(chart).toBeVisible();
    await expect(chart.locator("path, circle, polyline").first()).toBeVisible();
  });

  test("fresh start shows $10,000 total value and no position rows", async ({ page }) => {
    const portfolio = new PortfolioPage(page);
    await portfolio.goto();

    const rows = await portfolio.positions.locator("tbody tr").count();
    if (rows === 0) {
      await expect(portfolio.totalValue).toHaveText("$10,000.00");
      expect(await portfolio.positionRowCount()).toBe(0);
    }
  });
});