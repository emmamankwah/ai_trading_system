import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OverviewPage } from '@/pages/OverviewPage';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

afterEach(() => vi.restoreAllMocks());

describe('OverviewPage with latest demo trade report', () => {
  it('renders latest verified $50 demo trade report card on Command Center', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/trades/reports/latest')) {
        return new Response(JSON.stringify(SAMPLE_TRADE_REPORT), { status: 200 });
      }
      if (url.includes('/api/v1/portfolio')) {
        return new Response(
          JSON.stringify({
            execution_mode: 'paper_sim',
            account_ccy: 'USD',
            balance: '10084.30',
            equity: '10084.30',
            margin_used: '0.00',
            free_margin: '10084.30',
            margin_level_pct: null,
            floating_pnl: '0.00',
            daily_pnl: '84.30',
            daily_start_equity: '10000.00',
            peak_equity: '10084.30',
            daily_dd_pct: '0',
            weekly_dd_pct: '0',
            max_dd_pct: '0',
            open_positions_count: 0,
            captured_at_utc: '2026-10-05T17:00:00Z',
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <OverviewPage />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText('Latest Demo Trade Report')).toBeInTheDocument();
      expect(screen.getByText('$50.00')).toBeInTheDocument();
    });
  });
});
