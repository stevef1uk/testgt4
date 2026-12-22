import { Locator, Page } from "@playwright/test";

/** Page object for the trading panel. Selectors use data-testid attributes from TradingPanel.tsx. */
export class TradePage {
  readonly page: Page;
  readonly panel: Locator;
  readonly tickerInput: Locator;
  readonly quantityInput: Locator;
  readonly buyButton: Locator;
  readonly sellButton: Locator;
  readonly status: Locator;

  constructor(page: Page) {
    this.page = page;
    this.panel = page.getByTestId("trading-panel");
    this.tickerInput = page.getByTestId("trade-ticker");
    this.quantityInput = page.getByTestId("trade-quantity");
    this.buyButton = page.getByTestId("trade-buy");
    this.sellButton = page.getByTestId("trade-sell");
    this.status = page.getByTestId("trade-status");
  }

  async goto(): Promise<void> {
    // Uses the Playwright config's baseURL (BASE_URL), so the same page object works
    // against localhost and the Docker-internal app host.
    await this.page.goto("/");
    await this.panel.waitFor();
  }

  /** Returns the inline trade confirmation or error text (empty string when absent). */
  async statusText(): Promise<string> {
    return (await this.status.textContent()) ?? "";
  }

  /** Returns the inline error message text (empty string when absent). */
  async errorMessage(): Promise<string> {
    return (await this.status.textContent()) ?? "";
  }

  /** Places a market order for the given ticker, quantity and side. */
  async placeOrder(ticker: string, quantity: number, side: "buy" | "sell"): Promise<void> {
    await this.tickerInput.fill(ticker);
    await this.quantityInput.fill(String(quantity));
    if (side === "buy") {
      await this.buyButton.click();
    } else {
      await this.sellButton.click();
    }
  }

  async buy(ticker: string, quantity: number): Promise<void> {
    await this.placeOrder(ticker, quantity, "buy");
  }

  async sell(ticker: string, quantity: number): Promise<void> {
    await this.placeOrder(ticker, quantity, "sell");
  }
}