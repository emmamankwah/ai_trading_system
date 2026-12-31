import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { SafetyHeader } from '@/components/SafetyHeader';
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

  it('signs out via POST /api/v1/auth/logout, clears CSRF, and redirects to /login', async () => {
    setCsrfToken('csrf_active_tok');
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes('/api/v1/auth/logout')) {
        const headers = (init?.headers ?? {}) as Record<string, string>;
        expect(headers['X-CSRF-Token']).toBe('csrf_active_tok');
        return new Response(JSON.stringify({ status: 'logged_out' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response('{}', { status: 404 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/overview']}>
          <Routes>
            <Route
              path="/overview"
              element={
                <SafetyHeader
                  health={undefined}
                  killSwitch={undefined}
                  session={{
                    user_id: 'usr_1',
                    username: 'alice',
                    role: 'viewer',
                    session_expires_at_utc: '2026-12-31T20:00:00Z',
                    reauth_valid_until_utc: null,
                  }}
                  onOpenTrip={() => undefined}
                  onOpenRearm={() => undefined}
                />
              }
            />
            <Route path="/login" element={<div>Login Destination</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    fireEvent.click(screen.getByRole('button', { name: /Sign out/i }));
    await waitFor(() => {
      expect(screen.getByText('Login Destination')).toBeInTheDocument();
    });
    expect(getCsrfToken()).toBeNull();
    expect(fetchSpy).toHaveBeenCalled();
  });
});
