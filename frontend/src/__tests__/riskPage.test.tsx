import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { RiskPage } from '@/pages/RiskPage';

afterEach(() => vi.restoreAllMocks());

describe('RiskPage read-only $50 policy', () => {
  it('renders read-only risk policy and zero editable inputs', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/risk/policy')) {
        return new Response(
          JSON.stringify({
            policy_version_id: 'policy_v1_demo_default',
            approved_by_human: 'PENDING_HUMAN_RATIFICATION',
            effective_from_utc: '2026-10-05T00:00:00Z',
            limits: [{ key: 'risk_per_trade_pct', value: '0.5', unit: '%', label: 'Max risk per trade' }],
            daily_dd_limit_pct: '2.0',
            weekly_dd_limit_pct: '4.0',
            max_dd_limit_pct: '8.0',
            max_open_positions: 3,
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [], next_cursor: null }), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { container } = render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <RiskPage />
        </QueryClientProvider>
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText(/\$50\.00 \/ \$10,000 Demo/)).toBeInTheDocument();
      expect(screen.getByText('policy_v1_demo_default')).toBeInTheDocument();
    });
    expect(container.querySelectorAll('input, select, textarea').length).toBe(0);
  });
});
