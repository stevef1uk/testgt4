import { test, expect } from "@playwright/test";
import { WatchlistPage } from "../pages/watchlist.page";

const TICKER = "PYPL";

test.describe("watchlist", () => {
  test("add and remove a ticker through the UI, verified via GET /api/watchlist", async ({ page }) => {
    const watchlist = new WatchlistPage(page);

    await page.goto("/");
    await expect(watchlist.container).toBeVisible();

    // Add through the UI.
    await watchlist.addTicker(TICKER);
    await expect(watchlist.row(TICKER)).toBeVisible();

    // Verify server state.
    const afterAdd = await page.request.get("/api/watchlist");
    expect(afterAdd.ok()).toBeTruthy();
    const addedTickers = (await afterAdd.json()).map((item: { ticker: string }) => item.ticker);
    expect(addedTickers).toContain(TICKER);

    // Remove through the UI.
    await watchlist.removeTicker(TICKER);
    await expect(watchlist.row(TICKER)).toHaveCount(0);

    // Verify server state.
    const afterRemove = await page.request.get("/api/watchlist");
    expect(afterRemove.ok()).toBeTruthy();
    const remainingTickers = (await afterRemove.json()).map((item: { ticker: string }) => item.ticker);
    expect(remainingTickers).not.toContain(TICKER);
  });
});