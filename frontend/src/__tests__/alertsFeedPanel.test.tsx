import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AlertsFeedPanel } from '@/components/system/AlertsFeedPanel';

describe('AlertsFeedPanel', () => {
  it('renders severity and handles Operator Acknowledge click', () => {
    const onAck = vi.fn();
    render(
      <AlertsFeedPanel
        alerts={[
          {
            id: 'a1',
            severity: 'WARNING',
            code: 'STALE_FEED',
            message: 'Feed stale 20s',
            correlation_id: null,
            created_at_utc: '2026-10-05T14:00:00Z',
            acked_at_utc: null,
            acked_by: null,
          },
        ]}
        canAck={true}
        isSubmitting={false}
        onAck={onAck}
      />,
    );
    expect(screen.getByText('WARNING')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Acknowledge' }));
    expect(onAck).toHaveBeenCalledWith('a1');
  });
});
