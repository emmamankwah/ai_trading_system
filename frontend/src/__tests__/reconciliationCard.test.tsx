import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ReconciliationStatusCard } from '@/components/system/ReconciliationStatusCard';

describe('ReconciliationStatusCard', () => {
  it('renders OK and MISMATCH statuses accurately', () => {
    const { rerender } = render(
      <ReconciliationStatusCard reconciliation={{ last_run_utc: '2026-10-05T14:00:00Z', status: 'OK' }} />,
    );
    expect(screen.getByText('OK')).toBeInTheDocument();

    rerender(
      <ReconciliationStatusCard
        reconciliation={{ last_run_utc: '2026-10-05T14:01:00Z', status: 'MISMATCH' }}
      />,
    );
    expect(screen.getByText('MISMATCH')).toBeInTheDocument();
  });
});
