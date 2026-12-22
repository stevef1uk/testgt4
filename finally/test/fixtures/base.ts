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
    await use(dashboard);
  },
});

export { expect };