import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { RiskGateChecklist } from '@/components/reports/RiskGateChecklist';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('RiskGateChecklist', () => {
  it('renders $50 budget and rule check rows', () => {
    render(<RiskGateChecklist riskAudit={SAMPLE_TRADE_REPORT.risk_audit} />);
    expect(screen.getByText(/Budget: \$50\.00/)).toBeInTheDocument();
    expect(screen.getByText('Kill Switch')).toBeInTheDocument();
    expect(screen.getByText('Position Sizing')).toBeInTheDocument();
  });
});
