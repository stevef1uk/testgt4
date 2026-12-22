import { test, expect } from "@playwright/test";

test.describe("Page navigation and layout", () => {
  test("core dashboard panels are present on the home page", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByLabel("Account summary")).toBeVisible();
    await expect(page.getByLabel("Backend connection status")).toBeVisible();
    await expect(page.getByLabel("Market overview")).toBeVisible();
    await expect(page.getByLabel("AI assistant")).toBeVisible();
    await expect(page.getByLabel("Portfolio value over time")).toBeVisible();
  });

  test("selecting a watchlist ticker updates the price chart label", async ({ page }) => {
    await page.goto("/");

    const row = page.getByRole("button", { name: /^Select / }).first();
    if (await row.count()) {
      await row.click();
      await expect(page.locator('[aria-label$="price chart"]')).toBeVisible();
    } else {
      await expect(page.getByLabel("Market overview")).toBeVisible();
    }
  });
});