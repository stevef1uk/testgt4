import { type Locator, type Page, expect } from '@playwright/test';

/**
 * Page object for the FinAlly dashboard (single-page app served at "/").
 * Selectors are intentionally limited to role-based locators; add DOM-specific
 * locators only when they are documented in architecture.md / SPEC.md.
 */
/** Default watchlist tickers seeded by the backend (SPEC: ten default tickers). */
export const DEFAULT_TICKERS = [
  'AAPL',
  'GOOGL',
  'MSFT',
  'AMZN',
  'TSLA',
  'NVDA',
  'META',
  'JPM',
  'V',
  'NFLX',
] as const;

export class DashboardPage {
  readonly page: Page;
  readonly heading: Locator;
  readonly finAllyHeading: Locator;
  readonly cashValue: Locator;
  readonly connectionIndicator: Locator;

  constructor(page: Page) {
    this.page = page;
    this.heading = page.getByRole('heading').first();
    this.finAllyHeading = page.getByRole('heading', { name: 'FinAlly' });
    this.cashValue = page.getByText('$10,000', { exact: false }).first();
    this.connectionIndicator = page.getByText(/connected|live|connecting/i).first();
  }

  async goto(): Promise<void> {
    await this.page.goto('/');
  }

  /** Asserts the dashboard shell is rendered with its first-load invariants. */
  async expectLoaded(): Promise<void> {
    await expect(this.heading).toBeVisible();
    await expect(this.finAllyHeading).toBeVisible();
    await expect(this.cashValue).toBeVisible();
    await expect(this.connectionIndicator).toBeVisible();
    for (const ticker of DEFAULT_TICKERS) {
      await expect(this.page.getByText(ticker, { exact: true }).first()).toBeVisible();
    }
  }
}