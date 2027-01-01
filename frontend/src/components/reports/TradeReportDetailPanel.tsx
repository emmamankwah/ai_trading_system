import type { TradeExecutionReport } from '@/types/domain';
import { AIDecisionTracePanel } from './AIDecisionTracePanel';
import { MarketTrendBreakdown } from './MarketTrendBreakdown';
import { RiskGateChecklist } from './RiskGateChecklist';
import { TradeReportCard } from './TradeReportCard';

interface Props {
  report: TradeExecutionReport;
}

export function TradeReportDetailPanel({ report }: Props) {
  return (
    <div className="space-y-3">
      <TradeReportCard report={report} />
      <MarketTrendBreakdown context={report.market_context} />
      <AIDecisionTracePanel trace={report.ai_trace} />
      <RiskGateChecklist riskAudit={report.risk_audit} />
    </div>
  );
}
