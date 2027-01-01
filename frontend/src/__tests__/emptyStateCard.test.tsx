import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { EmptyStateCard } from '@/components/StatePanel';

describe('EmptyStateCard', () => {
  it('renders message and optional detail copy', () => {
    render(
      <EmptyStateCard
        message="No open demo positions"
        detail="Signals require deterministic risk approval."
      />,
    );
    expect(screen.getByText('No open demo positions')).toBeInTheDocument();
    expect(screen.getByText('Signals require deterministic risk approval.')).toBeInTheDocument();
  });
});
