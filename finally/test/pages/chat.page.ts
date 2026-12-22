import type { Page, Locator } from "@playwright/test";

/**
 * Page object for the AI chat assistant panel.
 * Selectors match ChatAssistant.tsx: aria-label "Chat message" input,
 * "Send" button, "Chat messages" list, and role="alert" error text.
 */
export class ChatPage {
  readonly page: Page;
  readonly input: Locator;
  readonly sendButton: Locator;
  readonly messages: Locator;
  readonly alert: Locator;

  constructor(page: Page) {
    this.page = page;
    this.input = page.getByLabel("Chat message", { exact: true });
    this.sendButton = page.getByRole("button", { name: "Send" });
    this.messages = page.getByRole("list", { name: "Chat messages" }).getByRole("listitem");
    this.alert = page.getByRole("alert");
  }

  async send(text: string): Promise<void> {
    await this.input.fill(text);
    await this.sendButton.click();
  }

  async lastReply(): Promise<string | null> {
    const count = await this.messages.count();
    if (count === 0) return null;
    return this.messages.nth(count - 1).textContent();
  }
}