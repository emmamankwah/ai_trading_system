import { Link } from 'react-router-dom';
import type { TradeExecutionReport } from '@/types/domain';
import { formatRMultiple } from '@/lib/decimal';

interface Props {
  report: TradeExecutionReport;
}

export function TradeReportCard({ report }: Props) {
  const isProfit = report.outcome === 'PROFIT';
  const isLoss = report.outcome === 'LOSS';
  const pnlColor = isProfit ? 'text-[#3FB950]' : isLoss ? 'text-[#F85149]' : 'text-[#E6EDF3]';

  return (
    <article className="space-y-3 rounded-md border border-[#2A3444] bg-[#121821] p-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="rounded bg-[#F2C94C]/20 px-1.5 py-0.5 text-[10px] font-bold text-[#F2C94C]">
            DEMO_DATA
          </span>
          <span className="text-sm font-semibold text-[#E6EDF3]">
            {report.symbol} {report.side} ({report.volume_lots} lots)
          </span>
          <span className={`font-semibold ${pnlColor}`}>{report.outcome}</span>
        </div>
        <Link
          to={`?inspect=${report.correlation_id}`}
          className="text-xs font-medium text-[#58A6FF] hover:underline"
        >
          Inspect full report →
        </Link>
      </div>

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">Risk Budget</dt>
          <dd className="font-mono-num font-semibold text-[#E6EDF3]">
            ${report.risk_audit.risk_budget_usd}
          </dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">Gross / Costs</dt>
          <dd className="font-mono-num text-[#E6EDF3]">
            ${report.gross_pnl_usd} / ${report.total_costs_usd}
          </dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">Net P&amp;L</dt>
          <dd className={`font-mono-num font-semibold ${pnlColor}`}>
            ${report.net_pnl_usd} ({formatRMultiple(report.r_multiple)})
          </dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">Audit Chain</dt>
          <dd className={report.audit_chain_verified ? 'text-[#56D364]' : 'text-[#F85149]'}>
            {report.audit_chain_verified ? 'VERIFIED' : 'INVALID'}
          </dd>
        </div>
      </dl>
    </article>
  );
}
