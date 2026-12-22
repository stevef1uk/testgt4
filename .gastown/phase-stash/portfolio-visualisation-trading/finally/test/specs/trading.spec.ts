import { test, expect, request as apiRequest } from "@playwright/test";
import { TradePage } from "../pages/trade.page";

async function getPortfolio(baseURL: string | undefined) {
  const api = await apiRequest.newContext({ baseURL });
  const res = await api.get("/api/portfolio");
  expect(res.status()).toBe(200);
  const body = await res.json();
  await api.dispose();
  return body as {
    cash_balance: number;
    positions: { ticker: string; quantity: number }[];
  };
}

function positionQty(portfolio: { positions: { ticker: string; quantity: number }[] }, ticker: string) {
  return portfolio.positions.find((p) => p.ticker === ticker)?.quantity ?? 0;
}

test.describe("Trading panel", () => {
  test("buying 10 AAPL updates status, cash and position", async ({ page, baseURL }) => {
    const trade = new TradePage(page);
    await trade.goto();
    const before = await getPortfolio(baseURL);

    await trade.buy("AAPL", 10);

    await expect(trade.status).toContainText("Bought 10 AAPL");
    const after = await getPortfolio(baseURL);
    expect(positionQty(after, "AAPL")).toBe(positionQty(before, "AAPL") + 10);
    expect(after.cash_balance).toBeLessThan(before.cash_balance);
  });

  test("selling 5 AAPL after buying 10 leaves 5 shares and credits cash", async ({ page, baseURL }) => {
    const trade = new TradePage(page);
    await trade.goto();
    await trade.buy("AAPL", 10);
    await expect(trade.status).toContainText("Bought 10 AAPL");
    const before = await getPortfolio(baseURL);

    await trade.sell("AAPL", 5);

    await expect(trade.status).toContainText("Sold 5 AAPL");
    const after = await getPortfolio(baseURL);
    expect(positionQty(after, "AAPL")).toBe(positionQty(before, "AAPL") - 5);
    expect(after.cash_balance).toBeGreaterThan(before.cash_balance);
  });

  test("selling more shares than held is rejected and changes nothing", async ({ page, baseURL }) => {
    const trade = new TradePage(page);
    await trade.goto();
    await trade.buy("AAPL", 5);
    await expect(trade.status).toContainText("Bought 5 AAPL");
    const before = await getPortfolio(baseURL);
    expect(positionQty(before, "AAPL")).toBeGreaterThanOrEqual(5);

    await trade.sell("AAPL", positionQty(before, "AAPL") + 1);

    await expect(trade.status).toContainText(/Insufficient|Trade failed|not enough/i);
    await expect(trade.status).not.toContainText("Sold");
    const after = await getPortfolio(baseURL);
    expect(positionQty(after, "AAPL")).toBe(positionQty(before, "AAPL"));
    expect(after.cash_balance).toBe(before.cash_balance);
  });

  test("selling a ticker without a position is rejected and changes nothing", async ({ page, baseURL }) => {
    const trade = new TradePage(page);
    await trade.goto();
    const before = await getPortfolio(baseURL);

    await trade.sell("NFLX", 1);

    await expect(trade.status).not.toContainText("Sold");
    const after = await getPortfolio(baseURL);
    expect(positionQty(after, "NFLX")).toBe(0);
    expect(after.cash_balance).toBe(before.cash_balance);
  });

  test("buying 999999 shares is rejected and cash and position are unchanged", async ({ page, baseURL }) => {
    const trade = new TradePage(page);
    await trade.goto();
    const before = await getPortfolio(baseURL);

    await trade.buy("AAPL", 999999);

    await expect(trade.status).toContainText(/Insufficient cash|Trade failed/);
    const after = await getPortfolio(baseURL);
    expect(after.cash_balance).toBe(before.cash_balance);
    expect(positionQty(after, "AAPL")).toBe(positionQty(before, "AAPL"));
  });

  test("invalid quantity is rejected client-side", async ({ page }) => {
    const trade = new TradePage(page);
    await trade.goto();

    await trade.buy("AAPL", 0);

    await expect(trade.status).toContainText("positive quantity");
  });
});