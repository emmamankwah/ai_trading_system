import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { KillSwitchBadge } from '@/components/StatusBadge';

describe('KillSwitchBadge states', () => {
  it.each(['ARMED', 'HALT_NEW_ENTRIES', 'EMERGENCY_FLATTEN', 'LOCKED_OUT', 'UNKNOWN'] as const)(
    'renders explicit label for %s',
    (state) => {
      render(<KillSwitchBadge state={state} />);
      expect(screen.getByText(state)).toBeInTheDocument();
    },
  );
});
