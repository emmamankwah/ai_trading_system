import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { TradeReportCard } from '@/components/reports/TradeReportCard';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('TradeReportCard', () => {
  it('renders DEMO_DATA watermark, $50 risk budget, net PnL, and audit status', () => {
    render(
      <MemoryRouter>
        <TradeReportCard report={SAMPLE_TRADE_REPORT} />
      </MemoryRouter>,
    );
    expect(screen.getByText('DEMO_DATA')).toBeInTheDocument();
    expect(screen.getByText('$50.00')).toBeInTheDocument();
    expect(screen.getByText(/\$84\.30/)).toBeInTheDocument();
    expect(screen.getByText('VERIFIED')).toBeInTheDocument();
  });
});
