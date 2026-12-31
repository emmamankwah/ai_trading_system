import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useSessionMe } from '@/hooks/useDashboardData';
import { getCsrfToken, setCsrfToken } from '@/lib/api';

function SessionProbe() {
  const session = useSessionMe();
  return <div>{session.data?.username ?? 'guest'}</div>;
}

describe('Session CSRF rehydration and logout sync', () => {
  afterEach(() => {
    setCsrfToken(null);
    vi.restoreAllMocks();
  });

  it('rehydrates in-memory CSRF token from GET /api/v1/auth/me', async () => {
    setCsrfToken(null);
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          user_id: 'usr_op',
          username: 'op',
          role: 'operator',
          session_expires_at_utc: '2026-12-31T20:00:00Z',
          reauth_valid_until_utc: null,
          csrf_token: 'csrf_rehydrated_123',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <SessionProbe />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(getCsrfToken()).toBe('csrf_rehydrated_123');
    });
  });
});
