import { test, expect } from './fixtures/base';
import { getHealth } from './api/helpers';

/**
 * End-to-end smoke suite for the FinAlly app. Limited to behavior documented
 * in architecture.md / SPEC.md: the SPA is served at "/" and the backend
 * exposes GET /api/health returning { status: "ok" }.
 */
test.describe('e2e smoke', () => {
  test('dashboard loads at root', async ({ dashboard }) => {
    await dashboard.expectLoaded();
  });

  test('health endpoint reports ok', async ({ request }) => {
    const status = await getHealth(request);
    expect(status).toBe(200);
    const response = await request.get('/api/health');
    expect(await response.json()).toMatchObject({ status: 'ok' });
  });
});