import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { InspectorDrawer } from '@/components/InspectorDrawer';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

afterEach(() => vi.restoreAllMocks());

describe('InspectorDrawer trade report drill-down', () => {
  it('renders full TradeReportDetailPanel for valid correlation UUID', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/trades/reports/')) {
        return new Response(JSON.stringify(SAMPLE_TRADE_REPORT), { status: 200 });
      }
      if (url.includes('/api/v1/signals/')) {
        return new Response('{}', { status: 404 });
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter initialEntries={[`/?inspect=${SAMPLE_TRADE_REPORT.correlation_id}`]}>
        <QueryClientProvider client={qc}>
          <InspectorDrawer />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText('Correlation Inspector')).toBeInTheDocument();
      expect(screen.getByText('AI Engine Decision Trace')).toBeInTheDocument();
    });
  });
});
