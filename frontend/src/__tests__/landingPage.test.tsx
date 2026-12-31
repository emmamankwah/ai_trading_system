import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from '@/App';

function renderAt(route: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[route]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('LandingPage safety and navigation', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });
  it('renders DEMO MODE ONLY badge, architecture sections, and zero live-trading toggles', () => {
    renderAt('/');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    expect(screen.getByText(/Autonomous FX Research/i)).toBeInTheDocument();
    expect(screen.getByText(/Four-zone isolated platform architecture/i)).toBeInTheDocument();
    expect(screen.getByText(/Six-point DemoGuard verification/i)).toBeInTheDocument();
    expect(screen.getByText(/Four-state fail-closed Kill Switch/i)).toBeInTheDocument();
    expect(screen.queryByText(/enable live trading/i)).not.toBeInTheDocument();
  });

  it('links to sign in, sign up, and command center routes', () => {
    renderAt('/');
    expect(screen.getByRole('link', { name: /Get Demo Access/i })).toHaveAttribute('href', '/signup');
    expect(screen.getByRole('link', { name: /Open Console/i })).toHaveAttribute('href', '/overview');
    expect(screen.getAllByRole('link', { name: /Sign In/i })[0]).toHaveAttribute('href', '/login');
  });

  it('displays live control-plane online badge when /api/v1/system/health responds', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          execution_mode: 'paper_sim',
          demo_verified: true,
          live_trading_enabled: false,
          runtime_llm_enabled: false,
          leds: { mt5: 'HEALTHY', feed: 'HEALTHY', db: 'HEALTHY', risk: 'HEALTHY' },
          components: [],
          ntp_skew_ms: 0,
          demo_verification: null,
          account_login_masked: null,
          margin_mode: null,
          reconciliation: { last_run_utc: null, status: 'NEVER' },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );
    renderAt('/');
    expect(await screen.findByText(/CONTROL PLANE ONLINE · PAPER_SIM/i)).toBeInTheDocument();
  });
});
