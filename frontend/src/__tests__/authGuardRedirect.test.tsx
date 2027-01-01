import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { QueryPanelState } from '@/components/StatePanel';
import { HttpApiError } from '@/lib/api';

describe('QueryPanelState retry interaction', () => {
  it('displays HttpApiError request_id and invokes onRetry callback', () => {
    const onRetry = vi.fn();
    const err = new HttpApiError(503, 'GATEWAY_OFFLINE', 'MT5 gateway offline', 'req-xyz-1');
    render(<QueryPanelState isLoading={false} error={err} onRetry={onRetry} title="Health" />);
    expect(screen.getByText(/GATEWAY_OFFLINE/)).toBeInTheDocument();
    expect(screen.getByText(/req-xyz-1/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
