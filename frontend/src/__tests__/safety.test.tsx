import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { App } from '@/App';
import { OrderStatusBadge } from '@/components/StatusBadge';
import { formatMoney, formatPrice, sanitizeCsvCell, sanitizeCsvHeaderValue } from '@/lib/decimal';
import { OrderStatusSchema } from '@/types/domain';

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

describe('Decimal & CSV Safety Guards', () => {
  it('formats DecimalString prices without float rounding', () => {
    expect(formatPrice('1.10', 5)).toBe('1.10000');
    expect(formatPrice('151.234', 3)).toBe('151.234');
    expect(formatPrice(null, 5)).toBe('—');
  });

  it('formats money strings with grouping separators', () => {
    expect(formatMoney('1234567.8', 'USD')).toBe('USD 1,234,567.80');
    expect(formatMoney('-12.50', 'USD')).toBe('USD -12.50');
  });

  it('sanitizes CSV formula injection payloads and header CR/LF', () => {
    expect(sanitizeCsvCell('=CMD()')).toBe("'=CMD()");
    expect(sanitizeCsvCell(' +SUM(A1)')).toBe("' +SUM(A1)");
    expect(sanitizeCsvCell('\t@evil')).toBe("'\t@evil");
    expect(sanitizeCsvCell('-12.50')).toBe('-12.50');
    expect(sanitizeCsvHeaderValue('admin\r\n#evil')).toBe('admin  #evil');
  });
});

describe('10-State OrderStatusBadge', () => {
  it('renders all 10 canonical states and handles unknown status', () => {
    for (const status of OrderStatusSchema.options) {
      const { unmount } = render(<OrderStatusBadge status={status} />);
      expect(screen.getByText(/.+/)).toBeInTheDocument();
      unmount();
    }
    render(<OrderStatusBadge status="BOGUS_STATE" />);
    expect(screen.getByText(/Unrecognised status: BOGUS_STATE/i)).toBeInTheDocument();
  });
});

describe('Global Safety Shell & Non-Goals', () => {
  it('renders DEMO MODE ONLY badge on /overview and /login', () => {
    const { unmount } = renderAt('/overview');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    expect(screen.queryByText(/enable live trading/i)).not.toBeInTheDocument();
    unmount();

    renderAt('/login');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
  });

  it('renders Risk Console with zero editable inputs', () => {
    const { container } = renderAt('/risk');
    expect(container.querySelectorAll('input, select, textarea')).toHaveLength(0);
  });
});
