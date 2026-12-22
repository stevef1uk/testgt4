import { defineConfig, devices } from '@playwright/test';

const baseURL = process.env.BASE_URL ?? 'http://127.0.0.1:8010';

export default defineConfig({
  testDir: '.',
  testMatch: ['e2e.spec.ts', 'specs/**/*.spec.ts'],
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL,
    trace: 'on-first-retry',
  },
  // When BASE_URL is provided (e.g. docker-compose E2E, where the app runs in
  // its own container), do not try to start a host-only server here.
  webServer: process.env.BASE_URL ? undefined : {
    command:
      'rm -f ../db/finally.db && cd ../frontend && npm run build && cd ../backend && LLM_MOCK=true START_MARKET_TASK=1 FRONTEND_OUT_DIR=../frontend/out uv run python -m uvicorn app.main:app --host 127.0.0.1 --port 8010',
    url: 'http://127.0.0.1:8010/api/health',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});