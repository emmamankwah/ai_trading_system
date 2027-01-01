import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { PositionsPage } from '@/pages/PositionsPage';

function makeClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

afterEach(() => {
  vi.restoreAllMocks();
});

function mockPositions(role: 'operator' | 'viewer') {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input);
    if (url.includes('/api/v1/auth/me')) {
      return new Response(
        JSON.stringify({
          user_id: 'u1',
          username: role,
          role,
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
            entry_price: '1.08500',
            current_sl: '1.08300',
            current_tp: '1.08900',
            unrealized_pnl: '12.50',
            status: 'OPEN',
            opened_at_utc: '2026-10-01T12:00:00Z',
          },
        ]),
        { status: 200 },
      );
    }
    return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
  });
}

describe('PositionsPage close-only RBAC visibility', () => {
  it('shows Close Position button for operator and hides it for viewer', async () => {
    mockPositions('operator');
    const { unmount } = render(
      <QueryClientProvider client={makeClient()}>
        <PositionsPage />
      </QueryClientProvider>,
    );
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Close Position' })).toBeInTheDocument();
    });
    unmount();

    mockPositions('viewer');
    render(
      <QueryClientProvider client={makeClient()}>
        <PositionsPage />
      </QueryClientProvider>,
    );
    await waitFor(() => {
      expect(screen.getByText(/EURUSD BUY/)).toBeInTheDocument();
    });
    expect(screen.queryByRole('button', { name: 'Close Position' })).not.toBeInTheDocument();
  });
});
