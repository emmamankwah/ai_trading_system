import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { DemoSafetyStrip } from '@/components/auth/DemoSafetyStrip';

describe('DemoSafetyStrip', () => {
  it('displays hard demo-mode safety reminder', () => {
    render(
      <MemoryRouter>
        <DemoSafetyStrip />
      </MemoryRouter>,
    );
    expect(screen.getByText(/DEMO/i)).toBeInTheDocument();
  });
});
