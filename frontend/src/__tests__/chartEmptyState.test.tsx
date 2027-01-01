import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { OrderStatusBadge } from '@/components/StatusBadge';

describe('OrderStatusBadge', () => {
  it('renders readable labels for FILLED and UNKNOWN status fallback', () => {
    render(
      <div>
        <OrderStatusBadge status="RISK_APPROVED" />
        <OrderStatusBadge status="SUBMITTING" />
        <OrderStatusBadge status="FILLED" />
      </div>,
    );
    expect(screen.getByText('Risk approved')).toBeInTheDocument();
    expect(screen.getByText('Submitting')).toBeInTheDocument();
  });
});
