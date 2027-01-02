import { Link } from 'react-router-dom';
import { SideBadge } from '@/components/MarketBadges';
import type { TradeExecutionReport } from '@/types/domain';
import { formatRMultiple } from '@/lib/decimal';

interface Props {
  report: TradeExecutionReport;
}

export function TradeReportCard({ report }: Props) {
  const isProfit = report.outcome === 'PROFIT';
  const isLoss = report.outcome === 'LOSS';
  const pnlColor = isProfit ? 'text-market-bull' : isLoss ? 'text-market-bear' : 'text-fg-primary';

  return (
    <article className="space-y-3 rounded-md border border-hairline bg-surface-1 p-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded border border-gov-warning/45 bg-gov-warning/12 px-1.5 py-0.5 text-[11px] font-bold text-gov-warning">
            DEMO_DATA
          </span>
          <span className="text-sm font-semibold text-fg-primary">{report.symbol}</span>
          <SideBadge side={report.side} />
          <span className="font-mono-num text-fg-secondary">({report.volume_lots} lots)</span>
          <span className={`font-semibold ${pnlColor}`}>{report.outcome}</span>
        </div>
        <Link
          to={`?inspect=${report.correlation_id}`}
          className="text-xs font-medium text-accent-sky hover:underline"
        >
          Inspect full report →
        </Link>
      </div>

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div>
          <dt className="text-[11px] text-fg-secondary">Risk Budget</dt>
          <dd className="font-mono-num font-semibold text-fg-primary">
            ${report.risk_audit.risk_budget_usd}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">Gross / Costs</dt>
          <dd className="font-mono-num text-fg-primary">
            ${report.gross_pnl_usd} / ${report.total_costs_usd}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">Net P&amp;L</dt>
          <dd className={`font-mono-num font-semibold ${pnlColor}`}>
            ${report.net_pnl_usd} ({formatRMultiple(report.r_multiple)})
          </dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">Audit Chain</dt>
          <dd className={report.audit_chain_verified ? 'text-gov-positive' : 'text-gov-negative'}>
            {report.audit_chain_verified ? 'VERIFIED' : 'INVALID'}
          </dd>
        </div>
      </dl>
    </article>
  );
}
