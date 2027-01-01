import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { IntelligencePage } from '@/pages/IntelligencePage';

afterEach(() => vi.restoreAllMocks());

describe('IntelligencePage HITL Approve mutation', () => {
  it('posts operator APPROVE decision to /api/v1/safety/approvals/{id}/decision', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes('/decision') && init?.method === 'POST') {
        return new Response(
          JSON.stringify({
            proposal_id: '11111111-1111-1111-1111-111111111111',
            outcome: 'RISK_APPROVED_ORDER_CREATED',
            order_id: 'ord-1',
            rejection_codes: [],
          }),
          { status: 200 },
        );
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
      if (url.includes('/api/v1/safety/approvals')) {
        return new Response(
          JSON.stringify([
            {
              proposal_id: '11111111-1111-1111-1111-111111111111',
              correlation_id: '22222222-2222-2222-2222-222222222222',
              symbol: 'EURUSD',
              side: 'BUY',
              entry_price_ref: '1.10809',
              proposed_sl: '1.10659',
              proposed_tp: '1.11109',
              evaluation_verdict: 'PASS',
              indicative_risk: null,
              created_at_utc: '2026-10-05T14:00:00Z',
              expires_at_utc: '2026-10-05T14:01:00Z',
            },
          ]),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <IntelligencePage />
      </QueryClientProvider>,
    );
    const btn = await screen.findByRole('button', { name: /Approve \(Re-run Risk\)/i });
    fireEvent.click(btn);
    await waitFor(() => {
      const calledDecision = fetchSpy.mock.calls.some(
        ([u, i]) => String(u).includes('/decision') && i?.method === 'POST',
      );
      expect(calledDecision).toBe(true);
    });
  });
});
