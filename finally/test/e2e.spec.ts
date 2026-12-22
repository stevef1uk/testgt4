import { test, expect } from './fixtures/base';
import { getHealth } from './api/helpers';
import { WatchlistPage } from './pages/watchlist.page';
import { TradePage } from './pages/trade.page';
import { ChatPage } from './pages/chat.page';

const DEFAULT_TICKERS = [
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
];

/**
 * Root e2e suite for FinAlly. Covers the smoke contract (SPA served at "/",
 * GET /api/health) and an end-to-end user journey across the dashboard,
 * navigation, watchlist, trading panel and AI chat assistant.
 *
 * State-mutating steps are reversed before the journey finishes so the seeded
 * database stays pristine for the per-feature specs that run afterwards.
 */
test.describe('e2e smoke', () => {
  test('dashboard loads at root', async ({ dashboard }) => {
    await dashboard.expectLoaded();
    await expect(dashboard.page).toHaveTitle(/FinAlly/);
    await expect(dashboard.page.getByTestId('header')).toContainText('FinAlly');
  });

  test('health endpoint reports ok', async ({ request }) => {
    const status = await getHealth(request);
    expect(status).toBe(200);
    const response = await request.get('/api/health');
    expect(await response.json()).toMatchObject({ status: 'ok' });
  });
});

test.describe('end-to-end user journey', () => {
  test('dashboard, navigation, watchlist, chat and trade validation work together', async ({
    page,
  }) => {
    await page.goto('/');

    // 1. Connection status resolves to connected via the health endpoint.
    const status = page.getByLabel('Backend connection status');
    await expect(status).toContainText('Backend connection: connected');

    // 2. The default watchlist renders all ten seeded tickers.
    for (const ticker of DEFAULT_TICKERS) {
      await expect(page.getByTestId(`watchlist-row-${ticker}`)).toBeVisible();
    }

    // 3. Selecting a ticker drives the price chart.
    const aaplRow = page.getByTestId('watchlist-row-AAPL');
    const msftRow = page.getByTestId('watchlist-row-MSFT');
    await aaplRow.getByRole('button', { name: 'AAPL', exact: true }).click();
    await expect(page.getByTestId('price-chart')).toContainText('AAPL');
    await msftRow.getByRole('button', { name: 'MSFT', exact: true }).click();
    await expect(page.getByTestId('price-chart')).toContainText('MSFT');

    // 4. Add a ticker through the watchlist UI, verify the API state, then remove it.
    const watchlist = new WatchlistPage(page);
    await watchlist.addTicker('PYPL');
    await expect(watchlist.row('PYPL')).toBeVisible();
    const apiAfterAdd = await page.request.get('/api/watchlist');
    expect(apiAfterAdd.ok()).toBeTruthy();
    expect(
      (await apiAfterAdd.json()).map((item: { ticker: string }) => item.ticker),
    ).toContain('PYPL');
    await watchlist.removeTicker('PYPL');
    await expect(watchlist.row('PYPL')).toHaveCount(0);

    // 5. The trade panel rejects an unaffordable order and leaves state untouched.
    const before = await (await page.request.get('/api/portfolio')).json();
    const trade = new TradePage(page);
    await trade.buy('AAPL', 999999);
    await expect(trade.status).toContainText(/Insufficient cash|Trade failed/);
    const after = await (await page.request.get('/api/portfolio')).json();
    expect(after.cash_balance).toBe(before.cash_balance);

    // 6. The AI chat assistant answers a portfolio question with clean text.
    const chat = new ChatPage(page);
    await chat.send('What is my cash balance?');
    await expect(page.locator('[data-role="assistant"]')).toBeVisible();
    const reply = await chat.lastReply();
    expect(reply?.trim().length).toBeGreaterThan(0);
    expect(reply).not.toMatch(/^\{.*\}$/s);

    // 7. Portfolio visualisations render real content.
    await expect(page.getByTestId('portfolio-heatmap')).toBeVisible();
    await expect(page.getByTestId('pnl-chart')).toBeVisible();
  });
});