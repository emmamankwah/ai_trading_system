import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { PositionsPage } from '@/pages/PositionsPage';

afterEach(() => vi.restoreAllMocks());

describe('PositionsPage close-only mutation', () => {
  it('invokes POST /api/v1/trades/open/{id}/close when operator clicks Close Position', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes('/close') && init?.method === 'POST') {
        return new Response(JSON.stringify({ order: {}, trade: {} }), { status: 200 });
      }
      if (url.includes('/api/v1/auth/me')) {
        return new Response(
          JSON.stringify({
            user_id: 'u1',
            username: 'op',
            role: 'operator',
            session_expires_at_utc: '2027-01-01T00:00:00Z',
            reauth_valid_until_utc: null,
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/trades/open')) {
        return new Response(
          JSON.stringify([
            {
              position_id: 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
              correlation_id: 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
              execution_mode: 'paper_sim',
              symbol: 'EURUSD',
              side: 'BUY',
              open_lot: '0.10',
              remaining_lot: '0.10',
              entry_price: '1.10809',
              current_sl: '1.10659',
              current_tp: '1.11109',
              unrealized_pnl: '12.50',
              status: 'OPEN',
              opened_at_utc: '2026-10-05T14:00:00Z',
            },
          ]),
          { status: 200 },
        );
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
    const btn = await screen.findByRole('button', { name: 'Close Position' });
    fireEvent.click(btn);
    await waitFor(() => {
      expect(
        fetchSpy.mock.calls.some(([u, i]) => String(u).includes('/close') && i?.method === 'POST'),
      ).toBe(true);
    });
  });
});
