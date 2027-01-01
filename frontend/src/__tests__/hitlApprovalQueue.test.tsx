import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { HitlApprovalQueue } from '@/components/intelligence/HitlApprovalQueue';

describe('HitlApprovalQueue RBAC', () => {
  it('hides Approve/Reject buttons when viewer cannot decide', () => {
    render(
      <HitlApprovalQueue
        approvals={[
          {
            proposal_id: 'p1',
            correlation_id: 'c1',
            symbol: 'EURUSD',
            side: 'BUY',
            entry_price_ref: '1.10809',
            proposed_sl: '1.10659',
            proposed_tp: '1.11109',
            evaluation_verdict: 'PASS',
            indicative_risk: null,
            created_at_utc: '2026-10-05T14:00:00Z',
            expires_at_utc: '2026-10-05T14:01:00Z',
          },
        ]}
        canDecide={false}
        isSubmitting={false}
        onDecision={vi.fn()}
      />,
    );
    expect(screen.getByText(/Operator role required/i)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Approve/i })).not.toBeInTheDocument();
  });
});
