import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SafetyHeader } from '@/components/SafetyHeader';

afterEach(() => vi.restoreAllMocks());

describe('SafetyHeader unacked alert badge', () => {
  it('shows unacked alert count badge in top safety bar', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/alerts')) {
        return new Response(
          JSON.stringify([
            {
              id: 'a1',
              severity: 'WARNING',
              code: 'TEST',
              message: 'msg',
              correlation_id: null,
              created_at_utc: '2026-10-05T14:00:00Z',
              acked_at_utc: null,
              acked_by: null,
            },
          ]),
          { status: 200 },
        );
      }
      return new Response('{}', { status: 404 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <SafetyHeader
            health={undefined}
            killSwitch={undefined}
            session={undefined}
            onOpenTrip={vi.fn()}
            onOpenRearm={vi.fn()}
          />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText('1 alert')).toBeInTheDocument();
    });
  });
});
