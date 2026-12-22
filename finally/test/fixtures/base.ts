import { test as base, expect } from '@playwright/test';
import { DashboardPage } from '../pages/dashboard.page';

/**
 * Shared Playwright fixtures for the FinAlly e2e suite.
 * `dashboard` provides a DashboardPage already navigated to "/".
 */
type FinAllyFixtures = {
  dashboard: DashboardPage;
};

export const test = base.extend<FinAllyFixtures>({
  dashboard: async ({ page }, use) => {
    const dashboard = new DashboardPage(page);
    await dashboard.goto();
    // Wait for the SSE stream to report a connected status before handing
    // the page to tests, so price and status assertions see live data.
    await expect(dashboard.connectionIndicator).toHaveText(/connected|live/i, {
      timeout: 15_000,
    });
    await use(dashboard);
  },
});

export { expect };