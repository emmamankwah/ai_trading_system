import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { RiskGateChecklist } from '@/components/reports';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('RiskGateChecklist failed gate rendering', () => {
  it('surfaces rejection code when a gate fails', () => {
    const failed = {
      ...SAMPLE_TRADE_REPORT.risk_audit,
      rule_checks: [
        {
          gate: 0,
          rule: 'Kill Switch',
          passed: false,
          observed: 'LOCKED_OUT',
          limit: 'ARMED',
          math: null,
          code: 'KILL_SWITCH_ACTIVE',
        },
      ],
    };
    render(<RiskGateChecklist riskAudit={failed} />);
    expect(screen.getByText('FAIL')).toBeInTheDocument();
    expect(screen.getByText(/LOCKED_OUT/)).toBeInTheDocument();
  });
});
