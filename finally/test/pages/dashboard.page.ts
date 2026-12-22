import { type Locator, type Page, expect } from '@playwright/test';

/**
 * Page object for the FinAlly dashboard (single-page app served at "/").
 * Selectors are intentionally limited to role-based locators; add DOM-specific
 * locators only when they are documented in architecture.md / SPEC.md.
 */
export class DashboardPage {
  readonly page: Page;
  readonly heading: Locator;

  constructor(page: Page) {
    this.page = page;
    this.heading = page.getByRole('heading').first();
  }

  async goto(): Promise<void> {
    await this.page.goto('/');
  }

  async expectLoaded(): Promise<void> {
    await expect(this.heading).toBeVisible();
  }
}