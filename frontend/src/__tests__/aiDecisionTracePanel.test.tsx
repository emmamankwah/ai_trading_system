import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { AIDecisionTracePanel } from '@/components/reports/AIDecisionTracePanel';
import { SAMPLE_TRADE_REPORT } from './tradeReportFixture';

describe('AIDecisionTracePanel', () => {
  it('renders TA, ML, FA, fusion action, and independent evaluator badge', () => {
    render(<AIDecisionTracePanel trace={SAMPLE_TRADE_REPORT.ai_trace} />);
    expect(screen.getByText(/eval_regime_rr_v1/)).toBeInTheDocument();
    expect(screen.getByText(/BULLISH \(0\.990639\)/)).toBeInTheDocument();
    expect(screen.getByText(/BUY \(0\.7852\)/)).toBeInTheDocument();
  });
});
