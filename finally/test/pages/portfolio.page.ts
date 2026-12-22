import { Locator, Page } from "@playwright/test";

/** Page object for the portfolio dashboard. Selectors use data-testid attributes from the portfolio components. */
export class PortfolioPage {
  readonly page: Page;
  readonly summary: Locator;
  readonly cash: Locator;
  readonly totalValue: Locator;
  readonly unrealizedPnl: Locator;
  readonly positions: Locator;
  readonly tickerInput: Locator;
  readonly quantityInput: Locator;
  readonly buyButton: Locator;
  readonly sellButton: Locator;
  readonly heatmap: Locator;
  readonly pnlChart: Locator;

  constructor(page: Page) {
    this.page = page;
    this.summary = page.getByTestId("portfolio-summary");
    this.cash = page.getByTestId("portfolio-cash");
    this.totalValue = page.getByTestId("portfolio-total-value");
    this.unrealizedPnl = page.getByTestId("portfolio-unrealized-pnl");
    this.positions = page.getByTestId("positions-table");
    this.heatmap = page.getByTestId("portfolio-heatmap");
    this.pnlChart = page.getByTestId("pnl-chart-svg");
    this.tickerInput = page.getByTestId("trade-ticker");
    this.quantityInput = page.getByTestId("trade-quantity");
    this.buyButton = page.getByTestId("trade-buy");
    this.sellButton = page.getByTestId("trade-sell");
  }

  async goto(): Promise<void> {
    // Uses the Playwright config's baseURL (BASE_URL), so the same page object works
    // against localhost and the Docker-internal app host.
    await this.page.goto("/");
    await this.summary.waitFor();
  }

  /** Returns the summary total value text (e.g. "$10,000.00"). */
  async totalValueText(): Promise<string> {
    return (await this.totalValue.textContent()) ?? "";
  }

  /** Returns the number of rows currently rendered in the positions table. */
  async positionRowCount(): Promise<number> {
    return this.positions.getByRole("row").filter({ has: this.page.getByRole("cell") }).count();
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