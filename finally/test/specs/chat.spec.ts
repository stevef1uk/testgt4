import { test, expect } from "@playwright/test";

test.describe("AI chat assistant", () => {
  test("submitting a message adds it to the chat transcript", async ({ page }) => {
    await page.goto("/");

    const assistant = page.getByLabel("AI assistant");
    await expect(assistant).toBeVisible();

    const input = assistant.getByLabel("Chat message", { exact: true });
    const message = "What is my cash balance?";
    await input.fill(message);

    await assistant.locator('button[type="submit"]').click();

    const transcript = assistant.getByLabel("Chat messages");
    await expect(transcript.locator('li[data-role="user"]').filter({ hasText: message })).toBeVisible();
    await expect(input).toHaveValue("");
  });

  test("submit button is disabled while the input is empty", async ({ page }) => {
    await page.goto("/");

    const assistant = page.getByLabel("AI assistant");
    await expect(assistant.locator('button[type="submit"]')).toBeDisabled();

    await assistant.getByLabel("Chat message").fill("hello");
    await expect(assistant.locator('button[type="submit"]')).toBeEnabled();
  });
});