import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { TradeReportDetailPanel } from '@/components/reports/TradeReportDetailPanel';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('TradeReportDetailPanel', () => {
  it('composes summary, market trend, AI decision trace, and risk gates', () => {
    render(
      <MemoryRouter>
        <TradeReportDetailPanel report={SAMPLE_TRADE_REPORT} />
      </MemoryRouter>,
    );
    expect(screen.getByText('DEMO_DATA')).toBeInTheDocument();
    expect(screen.getByText(/Market Trend & Indicators/)).toBeInTheDocument();
    expect(screen.getByText('AI Engine Decision Trace')).toBeInTheDocument();
    expect(screen.getByText('Risk Engine Gates 0–9')).toBeInTheDocument();
  });
});
