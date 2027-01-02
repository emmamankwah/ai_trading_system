import Big from 'big.js';
import { Link } from 'react-router-dom';
import { SideBadge, SignedPnl } from '@/components/MarketBadges';
import { TradeReportCard } from '@/components/reports';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { KillSwitchBadge } from '@/components/StatusBadge';
import {
  useAlerts,
  useHitlApprovals,
  useKillSwitch,
  useLatestTradeReport,
  useOpenPositions,
  usePortfolio,
  useRiskPolicy,
  useRiskVerdicts,
} from '@/hooks/useDashboardData';
import {
  formatMoney,
  formatUtcShort,
  isNegativeDecimal,
  isPositiveDecimal,
  toChartNumber,
} from '@/lib/decimal';

export function OverviewPage() {
  const portfolio = usePortfolio();
  const policy = useRiskPolicy();
  const killSwitch = useKillSwitch();
  const approvals = useHitlApprovals();
  const positions = useOpenPositions();
  const alerts = useAlerts();
  const verdicts = useRiskVerdicts();
  const latestReport = useLatestTradeReport();

  const p = portfolio.data;
  const ccy = p?.account_ccy ?? 'USD';

  function renderPnl(val: string | undefined) {
    if (!val) return '—';
    const cls = isPositiveDecimal(val)
      ? 'text-[#3FB950]'
      : isNegativeDecimal(val)
        ? 'text-[#F85149]'
        : 'text-[#E6EDF3]';
    const prefix = isPositiveDecimal(val) ? '▲ +' : isNegativeDecimal(val) ? '▼ ' : '';
    return (
      <span className={`font-mono-num font-semibold ${cls}`}>
        {prefix}
        {formatMoney(val, ccy)}
      </span>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-[#E6EDF3]">Command Center</h1>
        {p && (
          <span className="font-mono-num text-xs text-[#9AA7B4]">
            as of {formatUtcShort(p.captured_at_utc)} UTC
          </span>
        )}
      </div>

      {/* KPI Strip */}
      {portfolio.isLoading || portfolio.error ? (
        <QueryPanelState
          isLoading={portfolio.isLoading}
          error={portfolio.error}
          onRetry={() => void portfolio.refetch()}
          title="Portfolio Snapshot"
        />
      ) : p ? (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4 xl:grid-cols-7">
          <KpiCard label="Balance" value={formatMoney(p.balance, ccy)} />
          <KpiCard label="Equity" value={formatMoney(p.equity, ccy)} />
          <KpiCard
            label="Margin Level"
            value={p.margin_level_pct ? `${p.margin_level_pct}%` : '—'}
          />
          <KpiCard label="Free Margin" value={formatMoney(p.free_margin, ccy)} />
          <KpiCard label="Floating P&L" node={renderPnl(p.floating_pnl)} />
          <KpiCard label="Daily P&L" node={renderPnl(p.daily_pnl)} />
          <KpiCard
            label="Open Positions"
            value={`${p.open_positions_count} / ${policy.data?.max_open_positions ?? '—'}`}
          />
        </div>
      ) : null}

      {/* Latest Verified Demo Trade Report */}
      {latestReport.data && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold text-[#E6EDF3]">Latest Demo Trade Report</h2>
          <TradeReportCard report={latestReport.data} />
        </section>
      )}

      {/* Drawdown + Safety State */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <h2 className="text-sm font-semibold text-[#E6EDF3]">Drawdown Circuit Breakers</h2>
          {p && policy.data ? (
            <div className="mt-3 space-y-3">
              <BreakerBar label="Daily" value={p.daily_dd_pct} limit={policy.data.daily_dd_limit_pct} />
              <BreakerBar label="Weekly" value={p.weekly_dd_pct} limit={policy.data.weekly_dd_limit_pct} />
              <BreakerBar label="Max" value={p.max_dd_pct} limit={policy.data.max_dd_limit_pct} />
              <p className="text-xs text-[#9AA7B4]">Daily reset at 17:00 America/New_York</p>
            </div>
          ) : (
            <p className="mt-2 text-xs text-[#7D8A99]">
              Awaiting PortfolioSnapshot & RiskPolicy (Phase 3).
            </p>
          )}
        </section>

        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <h2 className="text-sm font-semibold text-[#E6EDF3]">Safety State</h2>
          {killSwitch.error ? (
            <div className="mt-2">
              <QueryPanelState
                isLoading={killSwitch.isLoading}
                error={killSwitch.error}
                onRetry={() => void killSwitch.refetch()}
                title="Kill Switch"
              />
            </div>
          ) : (
            <div className="mt-3 space-y-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="text-[#9AA7B4]">Kill Switch:</span>
                <KillSwitchBadge state={killSwitch.data?.state ?? 'UNKNOWN'} />
              </div>
              {killSwitch.data && (
                <p className="text-[#9AA7B4]">
                  Changed{' '}
                  <span className="font-mono-num">
                    {formatUtcShort(killSwitch.data.updated_at_utc)} UTC
                  </span>{' '}
                  by {killSwitch.data.updated_by} · {killSwitch.data.trigger_reason ?? '—'}
                </p>
              )}
            </div>
          )}
        </section>
      </div>

      {/* HITL & Positions */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <h2 className="mb-2 text-sm font-semibold text-[#E6EDF3]">Pending HITL Approvals</h2>
          {approvals.isLoading || approvals.error ? (
            <QueryPanelState
              isLoading={approvals.isLoading}
              error={approvals.error}
              title="HITL Queue"
            />
          ) : approvals.data && approvals.data.length === 0 ? (
            <EmptyStateCard message="No proposals awaiting approval" />
          ) : (
            <ul className="space-y-2 text-xs">
              {approvals.data?.map((a) => (
                <li
                  key={a.proposal_id}
                  className="flex items-center justify-between rounded border border-[#2A3444] bg-[#0B0F14] px-3 py-2"
                >
                  <span>
                    {a.symbol} {a.side}
                  </span>
                  <Link
                    to={`?inspect=${a.correlation_id}`}
                    className="text-[#58A6FF] hover:underline"
                  >
                    Review →
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">Open Demo Positions</h2>
            <Link to="/positions" className="text-xs text-[#58A6FF] hover:underline">
              View all →
            </Link>
          </div>
          {positions.isLoading || positions.error ? (
            <QueryPanelState
              isLoading={positions.isLoading}
              error={positions.error}
              title="Open Positions"
            />
          ) : positions.data && positions.data.length === 0 ? (
            <EmptyStateCard message="No open demo positions" />
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-1">Pair</th>
                  <th className="py-1">Side</th>
                  <th className="py-1 text-right">Lots</th>
                  <th className="py-1 text-right">P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {positions.data?.slice(0, 5).map((pos) => (
                  <tr key={pos.position_id} className="border-b border-[#2A3444]/60">
                    <td className="py-1.5 font-medium text-[#E6EDF3]">{pos.symbol}</td>
                    <td className="py-1.5">{pos.side}</td>
                    <td className="py-1.5 text-right font-mono-num">{pos.remaining_lot}</td>
                    <td className="py-1.5 text-right font-mono-num">{renderPnl(pos.unrealized_pnl)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>

      {/* Alerts & Recent Risk Verdicts */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">Recent Alerts</h2>
            <Link to="/system" className="text-xs text-[#58A6FF] hover:underline">
              View all →
            </Link>
          </div>
          <QueryPanelState isLoading={alerts.isLoading} error={alerts.error} title="Alerts" />
          {alerts.data && alerts.data.length === 0 ? (
            <EmptyStateCard message="No active alerts" />
          ) : alerts.data && alerts.data.length > 0 ? (
            <ul className="space-y-1.5 text-xs">
              {alerts.data.slice(0, 5).map((al) => (
                <li
                  key={al.id}
                  className="flex items-center justify-between gap-2 border-b border-[#2A3444]/60 py-1.5"
                >
                  <span className="truncate text-[#E6EDF3]">
                    <span className="font-semibold text-[#D29922]">{al.severity}</span> ·{' '}
                    {al.message}
                  </span>
                  <span className="shrink-0 font-mono-num text-[#9AA7B4]">
                    {formatUtcShort(al.created_at_utc)}
                  </span>
                </li>
              ))}
            </ul>
          ) : null}
        </section>

        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">Recent Risk Verdicts</h2>
            <Link to="/risk" className="text-xs text-[#58A6FF] hover:underline">
              Risk Console →
            </Link>
          </div>
          <QueryPanelState
            isLoading={verdicts.isLoading}
            error={verdicts.error}
            title="Risk Verdicts"
          />
          {verdicts.data && verdicts.data.items.length === 0 ? (
            <EmptyStateCard message="No risk decisions recorded yet" />
          ) : verdicts.data && verdicts.data.items.length > 0 ? (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-1">Time</th>
                  <th className="py-1">Pair</th>
                  <th className="py-1">Verdict</th>
                  <th className="py-1 text-right">Code</th>
                </tr>
              </thead>
              <tbody>
                {verdicts.data.items.slice(0, 5).map((v) => (
                  <tr key={v.decision_id} className="border-b border-[#2A3444]/60">
                    <td className="py-1 font-mono-num text-[#9AA7B4]">
                      {formatUtcShort(v.decided_at_utc)}
                    </td>
                    <td className="py-1 font-medium text-[#E6EDF3]">
                      {v.symbol} {v.side}
                    </td>
                    <td
                      className={`py-1 font-semibold ${
                        v.verdict === 'APPROVED' ? 'text-[#26A69A]' : 'text-[#EF5350]'
                      }`}
                    >
                      {v.verdict}
                    </td>
                    <td className="py-1 text-right font-mono-num text-[#9AA7B4]">
                      {v.primary_code ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : null}
        </section>
      </div>
    </div>
  );
}

function KpiCard({
  label,
  value,
  node,
}: {
  label: string;
  value?: string;
  node?: React.ReactNode;
}) {
  return (
    <div className="rounded-md border border-[#2A3444] bg-[#121821] p-3">
      <div className="text-xs text-[#9AA7B4]">{label}</div>
      <div className="mt-1 font-mono-num text-sm font-semibold text-[#E6EDF3]">
        {node ?? value}
      </div>
    </div>
  );
}

function BreakerBar({ label, value, limit }: { label: string; value: string; limit: string }) {
  const num = toChartNumber(value);
  const lim = toChartNumber(limit) || 1;
  const ratio = Math.min(100, Math.max(0, (num / lim) * 100));
  const barColor =
    ratio >= 100 ? 'bg-[#F85149]' : ratio >= 70 ? 'bg-[#D29922]' : 'bg-[#58A6FF]';

  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-[#9AA7B4]">{label}</span>
        <span className="font-mono-num text-[#E6EDF3]">
          {value}% / {limit}% {ratio >= 100 ? '⛔ Breaker tripped' : ratio >= 70 ? '⚠ Warning' : ''}
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded bg-[#0B0F14]">
        <div className={`h-full ${barColor}`} style={{ width: `${ratio}%` }} />
      </div>
    </div>
  );
}
