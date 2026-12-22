import { test, expect } from "@playwright/test";

test.describe("MVP smoke", () => {
  test("home page renders the FinAlly shell with account summary", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "FinAlly" })).toBeVisible();
    const summary = page.getByLabel("Account summary");
    await expect(summary).toContainText("$10,000");
  });

  test("backend connection check reports a status after clicking the control", async ({ page }) => {
    await page.goto("/");
    const status = page.getByLabel("Backend connection status");
    await expect(status).toContainText("Backend connection:");

    await page.getByRole("button", { name: "Check backend connection" }).click();
    await expect(status).toContainText(/Backend connection: (connecting|connected|error)/);
    await expect(status).not.toContainText("Backend connection: connecting", { timeout: 10000 });
  });
});