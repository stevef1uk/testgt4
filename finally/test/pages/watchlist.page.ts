import { Page, Locator } from "@playwright/test";

/**
 * Page object for the watchlist sidebar.
 * Locators use only data-testid / aria-label values defined in Watchlist.tsx.
 */
export class WatchlistPage {
  readonly page: Page;
  readonly container: Locator;
  readonly input: Locator;
  readonly addButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.container = page.getByTestId("watchlist");
    this.input = page.getByLabel("Add ticker");
    this.addButton = page.getByTestId("watchlist-add");
  }

  row(ticker: string): Locator {
    return this.page.getByTestId(`watchlist-row-${ticker}`);
  }

  removeButton(ticker: string): Locator {
    return this.page.getByLabel(`Remove ${ticker}`);
  }

  /** Types a ticker into the add input and clicks the add button. */
  async addTicker(ticker: string): Promise<void> {
    await this.input.click();
    await this.input.fill(ticker);
    await this.addButton.click();
  }

  /** Clicks the remove control for a ticker's row. */
  async removeTicker(ticker: string): Promise<void> {
    await this.removeButton(ticker).click();
  }
}