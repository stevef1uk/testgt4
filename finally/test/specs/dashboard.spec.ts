import { test, expect } from '../fixtures/base';

/**
 * Dashboard smoke spec: the SPA loads at "/" and the backend health endpoint
 * reports ok. Interactive assertions belong to e2e.spec.ts once the UI
 * selectors are documented in architecture.md.
 */
test.describe('dashboard', () => {
  test('loads the dashboard heading', async ({ dashboard }) => {
    await dashboard.expectLoaded();
  });

  test('backend health endpoint responds ok', async ({ request }) => {
    const response = await request.get('/api/health');
    expect(response.status()).toBe(200);
    expect(await response.json()).toMatchObject({ status: 'ok' });
  });
});