import { test, expect } from '../fixtures/base';
import { DEFAULT_TICKERS } from '../pages/dashboard.page';

/**
 * Dashboard spec: first load shows the FinAlly heading, the $10,000 starting
 * cash, a connection indicator, and the ten default watchlist tickers.
 */
test.describe('dashboard', () => {
  test('first load shows FinAlly heading, $10,000 cash, connection indicator and ten tickers', async ({ dashboard }) => {
    await expect(dashboard.finAllyHeading).toBeVisible();
    await expect(dashboard.cashValue).toBeVisible();
    await expect(dashboard.connectionIndicator).toBeVisible();
    for (const ticker of DEFAULT_TICKERS) {
      await expect(dashboard.page.getByText(ticker, { exact: true }).first()).toBeVisible();
    }
    await dashboard.expectLoaded();
  });

  test('backend health endpoint responds ok', async ({ request }) => {
    const response = await request.get('/api/health');
    expect(response.status()).toBe(200);
    expect(await response.json()).toMatchObject({ status: 'ok' });
  });
});