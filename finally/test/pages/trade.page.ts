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
    const baseUrl = process.env.E2E_BASE_URL ?? "http://localhost:8010";
    await this.page.goto(new URL("/", baseUrl).toString());
    await this.panel.waitFor();
  }

  /** Returns the inline trade confirmation or error text (empty string when absent). */
  async statusText(): Promise<string> {
    return (await this.status.textContent()) ?? "";
  }

  async buy(ticker: string, quantity: number): Promise<void> {
    await this.tickerInput.fill(ticker);
    await this.quantityInput.fill(String(quantity));
    await this.buyButton.click();
  }

  async sell(ticker: string, quantity: number): Promise<void> {
    await this.tickerInput.fill(ticker);
    await this.quantityInput.fill(String(quantity));
    await this.sellButton.click();
  }
}