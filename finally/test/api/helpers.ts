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

export interface TradeRequest {
  ticker: string;
  quantity: number;
  side: 'buy' | 'sell';
}

/** Submits a market trade through the portfolio trade route. */
export async function postTrade(
  request: APIRequestContext,
  trade: TradeRequest,
): Promise<{ status: number; body: unknown }> {
  const response = await request.post('/api/portfolio/trade', { data: trade });
  return { status: response.status(), body: await response.json().catch(() => null) };
}

/** Adds a ticker to the watchlist. */
export async function addWatchlistTicker(
  request: APIRequestContext,
  ticker: string,
): Promise<{ status: number; body: unknown }> {
  const response = await request.post('/api/watchlist', { data: { ticker } });
  return { status: response.status(), body: await response.json().catch(() => null) };
}

/** Removes a ticker from the watchlist. */
export async function removeWatchlistTicker(
  request: APIRequestContext,
  ticker: string,
): Promise<{ status: number; body: unknown }> {
  const response = await request.delete(`/api/watchlist/${encodeURIComponent(ticker)}`);
  return { status: response.status(), body: await response.json().catch(() => null) };
}

/** Sends a chat message to the AI assistant. */
export async function postChatMessage(
  request: APIRequestContext,
  message: string,
): Promise<{ status: number; body: unknown }> {
  const response = await request.post('/api/chat', { data: { message } });
  return { status: response.status(), body: await response.json().catch(() => null) };
}