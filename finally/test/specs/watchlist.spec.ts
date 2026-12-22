import { test, expect, Page } from "@playwright/test";
import { WatchlistPage } from "../pages/watchlist.page";

const TICKER = "PYPL";
const BASE_URL = process.env.BASE_URL ?? "http://localhost:8010";

async function apiTickers(page: Page): Promise<string[]> {
  const res = await page.request.get(`${BASE_URL}/api/watchlist`);
  expect(res.ok()).toBeTruthy();
  return (await res.json()).map((item: { ticker: string }) => item.ticker);
}

test.describe("watchlist", () => {
  test("add and remove a ticker through the UI, verified via GET /api/watchlist", async ({ page }) => {
    const watchlist = new WatchlistPage(page);

    await page.goto(BASE_URL);
    await expect(watchlist.container).toBeVisible();

    // Add through the UI.
    await watchlist.addTicker(TICKER);
    await expect(watchlist.row(TICKER)).toBeVisible();

    // Verify server state.
    expect(await apiTickers(page)).toContain(TICKER);

    // Remove through the UI.
    await watchlist.removeTicker(TICKER);
    await expect(watchlist.row(TICKER)).toHaveCount(0);

    // Verify server state.
    expect(await apiTickers(page)).not.toContain(TICKER);
  });

  test("re-adding an existing ticker does not create a duplicate row", async ({ page }) => {
    const watchlist = new WatchlistPage(page);
    await page.goto(BASE_URL);
    await expect(watchlist.container).toBeVisible();
    await expect(watchlist.row("AAPL")).toBeVisible();

    await watchlist.addTicker("AAPL");

    await expect(page.getByTestId("watchlist-row-AAPL")).toHaveCount(1);
    const tickers = await apiTickers(page);
    expect(tickers.filter((t) => t === "AAPL").length).toBe(1);
  });

  test("watchlist rows display dollar prices", async ({ page }) => {
    await page.goto(BASE_URL);
    const rows = page.locator('[data-testid^="watchlist-row-"]');
    await expect(rows.first()).toBeVisible();

    await expect
      .poll(async () => {
        const texts = await rows.allInnerTexts();
        return texts.some((t) => /\$[\d,.]+/.test(t));
      }, { timeout: 10000 })
      .toBeTruthy();
  });

  test("a price element flashes green or red after an SSE push", async ({ page }) => {
    await page.goto(BASE_URL);
    // Price span is the first span inside the AAPL watchlist row.
    const price = page.getByTestId("watchlist-row-AAPL").locator("span").first();
    await expect(price).toBeVisible();
    const initialText = await price.innerText();

    // Wait for an SSE-driven price update to reach the DOM. The update must
    // change the displayed text AND leave the element in the green/red flash
    // state, so a static colour class alone cannot satisfy this check.
    await expect
      .poll(
        async () => {
          const text = await price.innerText();
          const cls = (await price.getAttribute("class")) ?? "";
          return text !== initialText && /text-(green|red)-400/.test(cls);
        },
        { timeout: 20000, intervals: [250] }
      )
      .toBe(true);
  });

  test("each watchlist row contains an SVG sparkline", async ({ page }) => {
    await page.goto(BASE_URL);
    const rows = page.locator('[data-testid^="watchlist-row-"]');
    await expect(rows.first()).toBeVisible();

    const count = await rows.count();
    expect(count).toBeGreaterThan(0);
    for (let i = 0; i < count; i++) {
      await expect(rows.nth(i).locator("svg").first()).toBeVisible();
    }
  });

  test("header shows the FinAlly heading and a visible connection status", async ({ page }) => {
    await page.goto(BASE_URL);
    const header = page.getByTestId("header");
    await expect(header).toContainText("FinAlly");
    await expect(page.getByTestId("connection-status")).toBeVisible();
  });

  test("sidebar landmark is visible", async ({ page }) => {
    await page.goto(BASE_URL);
    await expect(page.getByTestId("sidebar")).toBeVisible();
  });

  test("market overview shows ten tiles and a price changes within 5s", async ({ page }) => {
    await page.goto(BASE_URL);
    const tiles = page.locator('[data-testid^="market-tile-"]');
    await expect(tiles).toHaveCount(10);

    const firstPrice = page.locator('[data-testid^="market-tile-"]').first();
    const initial = await firstPrice.innerText();
    await expect
      .poll(async () => firstPrice.innerText(), { timeout: 5000 })
      .not.toBe(initial);
  });

  test("clicking AAPL then MSFT switches the price chart label", async ({ page }) => {
    await page.goto(BASE_URL);
    const chart = page.getByTestId("price-chart");

    await page.getByTestId("market-tile-AAPL").click();
    await expect(chart.getByText("AAPL", { exact: true })).toBeVisible();

    await page.getByTestId("market-tile-MSFT").click();
    await expect(chart.getByText("MSFT", { exact: true })).toBeVisible();
    await expect(chart.getByText("AAPL", { exact: true })).toHaveCount(0);
  });
});