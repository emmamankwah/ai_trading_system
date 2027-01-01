import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AnalyticsPage } from '@/pages/AnalyticsPage';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

afterEach(() => vi.restoreAllMocks());

describe('AnalyticsPage with latest demo trade report', () => {
  it('separates ML prediction quality from post-cost trade profitability', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/trades/reports/latest')) {
        return new Response(JSON.stringify(SAMPLE_TRADE_REPORT), { status: 200 });
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <AnalyticsPage />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText(/Prediction accuracy ≠ trading profitability/i)).toBeInTheDocument();
      expect(screen.getByText(/Latest ML: BULLISH/)).toBeInTheDocument();
    });
  });
});
