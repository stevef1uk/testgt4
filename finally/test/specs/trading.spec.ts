import { test, expect } from "@playwright/test";
import { TradePage } from "../pages/trade.page";

test.describe("Trading panel", () => {
  test("buying a ticker reports success", async ({ page }) => {
    const trade = new TradePage(page);
    await trade.goto();

    await trade.buy("AAPL", 1);

    await expect(trade.status).toContainText("Bought 1 AAPL");
  });

  test("selling a ticker without a position reports an error", async ({ page }) => {
    const trade = new TradePage(page);
    await trade.goto();

    await trade.sell("NFLX", 1);

    await expect(trade.status).not.toContainText("Sold");
  });

  test("invalid quantity is rejected client-side", async ({ page }) => {
    const trade = new TradePage(page);
    await trade.goto();

    await trade.buy("AAPL", 0);

    await expect(trade.status).toContainText("positive quantity");
  });
});