import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { TradeReportCard } from '@/components/reports';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('TradeReportCard viewer read-only view', () => {
  it('contains zero trade-execution buttons in report summary card', () => {
    render(
      <MemoryRouter>
        <TradeReportCard report={SAMPLE_TRADE_REPORT} />
      </MemoryRouter>,
    );
    expect(screen.queryByRole('button', { name: /buy|sell|execute/i })).not.toBeInTheDocument();
  });
});
