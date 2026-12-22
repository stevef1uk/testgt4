import type { APIRequestContext } from '@playwright/test';

/**
 * API helpers for the FinAlly e2e suite. Endpoint shapes come from the
 * backend routes (/api/health, /api/portfolio, /api/watchlist).
 */

export async function getHealth(request: APIRequestContext): Promise<number> {
  const response = await request.get('/api/health');
  return response.status();
}

export async function getPortfolio(request: APIRequestContext): Promise<unknown> {
  const response = await request.get('/api/portfolio');
  return response.json();
}

export async function getWatchlist(request: APIRequestContext): Promise<unknown> {
  const response = await request.get('/api/watchlist');
  return response.json();
}