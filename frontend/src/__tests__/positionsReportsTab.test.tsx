import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { PositionsPage } from '@/pages/PositionsPage';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';
import { MemoryRouter } from 'react-router-dom';

afterEach(() => vi.restoreAllMocks());

describe('PositionsPage Trade Reports tab', () => {
  it('displays recorded demo trade report count and renders card on tab switch', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/trades/reports')) {
        return new Response(JSON.stringify({ items: [SAMPLE_TRADE_REPORT], next_cursor: null }), {
          status: 200,
        });
      }
      if (url.includes('/api/v1/trades/open')) {
        return new Response('[]', { status: 200 });
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <PositionsPage />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    const tab = await screen.findByRole('tab', { name: /Trade Reports \(1\)/i });
    fireEvent.click(tab);
    await waitFor(() => {
      expect(screen.getByText('DEMO_DATA')).toBeInTheDocument();
      expect(screen.getByText('$50.00')).toBeInTheDocument();
    });
  });
});
