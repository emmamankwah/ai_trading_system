import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SignalCard } from '@/components/intelligence/SignalCard';

describe('SignalCard', () => {
  it('renders rejection codes and Tier-0 explanation summary', () => {
    render(
      <SignalCard
        signal={{
          correlation_id: 'c1',
          symbol: 'EURUSD',
          timeframe: 'M15',
          action: 'SELL',
          technical_bias: 'BEARISH',
          ml_prediction: null,
          fundamental_bias: null,
          confidence: '0.62',
          explanation: {
            correlation_id: 'c1',
            tier: 'TIER_0_TEMPLATE',
            summary: 'SELL EURUSD M15 test rationale',
            factors: [],
            estimated_cost_usd: '0',
            generated_at_utc: '2026-10-05T14:00:00Z',
          },
          proposal: null,
          evaluation: null,
          risk_verdict: 'REJECTED',
          rejection_codes: ['SPREAD_TOO_WIDE'],
          created_at_utc: '2026-10-05T14:00:00Z',
        }}
      />,
    );
    expect(screen.getByText('SELL EURUSD M15 test rationale')).toBeInTheDocument();
    expect(screen.getByText(/SPREAD_TOO_WIDE/)).toBeInTheDocument();
  });
});
