import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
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
});
