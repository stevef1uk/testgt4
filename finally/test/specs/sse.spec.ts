import { test, expect } from "@playwright/test";

test.describe("Live connection status", () => {
  test("backend connection status reflects the health endpoint result", async ({ page }) => {
    await page.route("**/api/health", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ status: "ok" }),
      }),
    );

    await page.goto("/");
    const status = page.getByLabel("Backend connection status");
    await expect(status).toContainText("Backend connection: connected");
  });

  test("a failing health endpoint shows the error state", async ({ page }) => {
    await page.route("**/api/health", (route) =>
      route.fulfill({ status: 500, contentType: "application/json", body: "{}" }),
    );

    await page.goto("/");
    const status = page.getByLabel("Backend connection status");
    await expect(status).toContainText("Backend connection: error");
  });

  test("clicking check connection re-requests the health endpoint", async ({ page }) => {
    let calls = 0;
    await page.route("**/api/health", (route) => {
      calls += 1;
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ status: "ok" }),
      });
    });

    await page.goto("/");
    await expect(page.getByLabel("Backend connection status")).toContainText("connected");
    const before = calls;

    await page.getByRole("button", { name: "Check backend connection" }).click();
    await expect.poll(() => calls).toBeGreaterThan(before);
  });
});