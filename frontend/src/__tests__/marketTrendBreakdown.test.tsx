import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { MarketTrendBreakdown } from '@/components/reports/MarketTrendBreakdown';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('MarketTrendBreakdown', () => {
  it('renders bullish trend, indicators, and checklist pass/fail statuses', () => {
    render(<MarketTrendBreakdown context={SAMPLE_TRADE_REPORT.market_context} />);
    expect(screen.getByText(/bullish \(strong\)/i)).toBeInTheDocument();
    expect(screen.getByText(/93\.04/)).toBeInTheDocument();
    expect(screen.getByText('EMA 20 above EMA 50')).toBeInTheDocument();
    expect(screen.getByText('PASS')).toBeInTheDocument();
    expect(screen.getByText('FAIL')).toBeInTheDocument();
  });
});
