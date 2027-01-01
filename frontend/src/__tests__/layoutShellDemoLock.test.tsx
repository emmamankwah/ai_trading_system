import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { AuthAlert } from '@/components/auth/AuthAlert';

describe('AuthAlert safety messaging', () => {
  it('renders error and info variants cleanly', () => {
    render(
      <div>
        <AuthAlert tone="error" message="Invalid demo credentials" />
        <AuthAlert tone="info" message="Demo mode only" />
      </div>,
    );
    expect(screen.getByText('Invalid demo credentials')).toBeInTheDocument();
    expect(screen.getByText('Demo mode only')).toBeInTheDocument();
  });
});
