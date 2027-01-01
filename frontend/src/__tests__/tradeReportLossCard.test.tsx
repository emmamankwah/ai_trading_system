import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { TradeReportCard } from '@/components/reports';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('TradeReportCard loss outcome rendering', () => {
  it('renders LOSS outcome cleanly with negative net P&L', () => {
    const lossReport = {
      ...SAMPLE_TRADE_REPORT,
      outcome: 'LOSS' as const,
      gross_pnl_usd: '-44.90',
      net_pnl_usd: '-50.00',
      r_multiple: '-1.00',
    };
    render(
      <MemoryRouter>
        <TradeReportCard report={lossReport} />
      </MemoryRouter>,
    );
    expect(screen.getByText('LOSS')).toBeInTheDocument();
    expect(screen.getByText(/-50\.00/)).toBeInTheDocument();
  });
});
