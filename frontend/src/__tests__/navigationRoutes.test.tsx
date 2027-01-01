import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { HealthBadge } from '@/components/StatusBadge';

describe('HealthBadge statuses', () => {
  it('renders HEALTHY, DEGRADED, DOWN, and UNKNOWN labels cleanly', () => {
    render(
      <MemoryRouter>
        <div>
          <HealthBadge level="HEALTHY" label="API" />
          <HealthBadge level="DEGRADED" label="Feed" />
          <HealthBadge level="DOWN" label="Gateway" />
          <HealthBadge level="UNKNOWN" label="Clock" />
        </div>
      </MemoryRouter>,
    );
    expect(screen.getByText('API')).toBeInTheDocument();
    expect(screen.getByText('Feed')).toBeInTheDocument();
    expect(screen.getByText('Gateway')).toBeInTheDocument();
    expect(screen.getByText('Clock')).toBeInTheDocument();
  });
});
