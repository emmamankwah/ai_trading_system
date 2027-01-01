import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { QueryPanelState } from '@/components/StatePanel';
import { BackendNotImplementedError } from '@/lib/api';

describe('QueryPanelState degraded and loading states', () => {
  it('renders loading skeleton when isLoading is true', () => {
    const { container } = render(
      <QueryPanelState isLoading error={null} title="Portfolio" />,
    );
    expect(container.querySelector('[aria-busy="true"]')).toBeInTheDocument();
  });

  it('renders phase placeholder on BackendNotImplementedError', () => {
    render(
      <QueryPanelState
        isLoading={false}
        error={new BackendNotImplementedError('Phase 5')}
        title="Signals"
      />,
    );
    expect(screen.getByText(/Backend endpoint not yet implemented/)).toBeInTheDocument();
    expect(screen.getByText(/Phase 6/)).toBeInTheDocument();
  });
});
