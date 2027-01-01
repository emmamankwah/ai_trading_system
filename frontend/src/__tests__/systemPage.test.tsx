import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SystemPage } from '@/pages/SystemPage';

afterEach(() => vi.restoreAllMocks());

describe('SystemPage reconciliation and LIVE_TRADING_ENABLED lock', () => {
  it('displays LIVE_TRADING_ENABLED = false and Broker Reconciliation card', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/system/health')) {
        return new Response(
          JSON.stringify({
            execution_mode: 'paper_sim',
            demo_verified: false,
            live_trading_enabled: false,
            runtime_llm_enabled: false,
            leds: { mt5: 'UNKNOWN', feed: 'HEALTHY', db: 'HEALTHY', risk: 'HEALTHY' },
            components: [],
            ntp_skew_ms: 0,
            demo_verification: null,
            account_login_masked: null,
            margin_mode: null,
            reconciliation: { last_run_utc: '2026-10-05T14:00:00Z', status: 'OK' },
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/alerts')) {
        return new Response('[]', { status: 200 });
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <SystemPage />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText('LIVE_TRADING_ENABLED = false')).toBeInTheDocument();
      expect(screen.getByText('Broker Reconciliation')).toBeInTheDocument();
      expect(screen.getByText('OK')).toBeInTheDocument();
    });
  });
});
