import { test, expect, type Page } from "@playwright/test";

// Dashboard modules that must render together on the application-polish page.
const MODULE_TEST_IDS = [
  "header",
  "sidebar",
  "watchlist",
  "market-overview",
  "price-chart",
  "portfolio-summary",
  "positions-table",
  "portfolio-heatmap",
  "pnl-chart",
  "trading-panel",
] as const;

/** Attach listeners that record console/page errors and failed /_next/static responses. */
function collectFailures(page: Page) {
  const consoleErrors: string[] = [];
  const staticFailures: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => consoleErrors.push(err.message));
  page.on("response", (res) => {
    if (res.url().includes("/_next/static/") && res.status() >= 400) {
      staticFailures.push(`${res.status()} ${res.url()}`);
    }
  });
  return { consoleErrors, staticFailures };
}

test.describe("Page navigation and layout", () => {
  test("all eleven dashboard modules render together on the home page", async ({ page }) => {
    const failures = collectFailures(page);
    await page.goto("/");

    for (const id of MODULE_TEST_IDS) {
      await expect(page.getByTestId(id)).toBeVisible();
    }
    await expect(page.getByLabel("AI assistant")).toBeVisible();
    await expect(page.getByLabel("Account summary")).toBeVisible();
    await expect(page.getByLabel("Backend connection status")).toBeVisible();

    expect(failures.consoleErrors).toEqual([]);
    expect(failures.staticFailures).toEqual([]);
  });

  test("selecting AAPL then MSFT switches the price chart and highlights the active row", async ({ page }) => {
    const failures = collectFailures(page);
    await page.goto("/");

    const aaplRow = page.getByTestId("watchlist-row-AAPL");
    const msftRow = page.getByTestId("watchlist-row-MSFT");
    await expect(aaplRow).toBeVisible();
    await expect(msftRow).toBeVisible();

    await aaplRow.getByRole("button", { name: "AAPL", exact: true }).click();
    await expect(page.getByRole("img", { name: "AAPL price chart" })).toBeVisible();
    await expect(aaplRow).toHaveClass(/bg-gray-800/);
    await expect(msftRow).not.toHaveClass(/bg-gray-800/);

    await msftRow.getByRole("button", { name: "MSFT", exact: true }).click();
    await expect(page.getByRole("img", { name: "MSFT price chart" })).toBeVisible();
    await expect(page.getByRole("img", { name: "AAPL price chart" })).toHaveCount(0);
    await expect(msftRow).toHaveClass(/bg-gray-800/);
    await expect(aaplRow).not.toHaveClass(/bg-gray-800/);

    expect(failures.consoleErrors).toEqual([]);
    expect(failures.staticFailures).toEqual([]);
  });
});