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
import { formatMoney, formatUtcShort, toChartNumber } from '@/lib/decimal';

function computeDailyReturnPct(dailyPnl: string | undefined, startEquity: string | undefined): string | null {
  if (!dailyPnl || !startEquity) return null;
  try {
    const start = new Big(startEquity);
    if (start.lte(0)) return null;
    const pct = new Big(dailyPnl).div(start).times(100);
    const fixed = pct.toFixed(2);
    return pct.gt(0) ? `+${fixed}%` : `${fixed}%`;
  } catch {
    return null;
  }
}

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
  const unackedAlertsCount = alerts.data?.filter((a) => !a.acked_at_utc).length ?? 0;
  const dailyPctLabel = p ? computeDailyReturnPct(p.daily_pnl, p.daily_start_equity) : null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-fg-primary">Command Center</h1>
        {p && (
          <span className="font-mono-num text-xs text-fg-secondary">
            as of {formatUtcShort(p.captured_at_utc)} UTC
          </span>
        )}
      </div>

      {/* Two-Tier KPI Hierarchy */}
      {portfolio.isLoading || portfolio.error ? (
        <QueryPanelState
          isLoading={portfolio.isLoading}
          error={portfolio.error}
          onRetry={() => void portfolio.refetch()}
          title="Portfolio Snapshot"
        />
      ) : p ? (
        <div className="space-y-3">
          {/* Row 1: 4 Primary Desk KPIs */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <PrimaryKpiCard
              label="Account Equity"
              value={formatMoney(p.equity, ccy)}
              helper={`Balance: ${formatMoney(p.balance, ccy)}`}
            />
            <PrimaryKpiCard
              label="Floating P&L"
              node={<SignedPnl value={p.floating_pnl} ccy={ccy} className="text-xl" />}
              helper="Unrealized mark-to-market"
            />
            <PrimaryKpiCard
              label="Daily P&L"
              node={<SignedPnl value={p.daily_pnl} ccy={ccy} className="text-xl" />}
              helper={
                dailyPctLabel
                  ? `${dailyPctLabel} vs daily start equity`
                  : `Start: ${formatMoney(p.daily_start_equity, ccy)}`
              }
            />
            <PrimaryKpiCard
              label="Margin Level"
              value={p.margin_level_pct ? `${p.margin_level_pct}%` : '—'}
              helper={`Free Margin: ${formatMoney(p.free_margin, ccy)}`}
            />
          </div>

          {/* Row 2: Compact Operational Strip */}
          <div className="grid grid-cols-2 gap-2.5 rounded-md border border-hairline bg-surface-1 px-4 py-3 md:grid-cols-4">
            <CompactStat
              label="Open Positions"
              value={`${p.open_positions_count} / ${policy.data?.max_open_positions ?? '—'}`}
            />
            <CompactStat
              label="Pending Approvals"
              value={`${approvals.data?.length ?? 0}`}
              tone={(approvals.data?.length ?? 0) > 0 ? 'text-gov-warning' : 'text-fg-primary'}
            />
            <CompactStat
              label="Unacked Alerts"
              value={`${unackedAlertsCount}`}
              tone={unackedAlertsCount > 0 ? 'text-gov-warning' : 'text-fg-primary'}
            />
            <CompactStat
              label="Execution Mode"
              value={p.execution_mode === 'paper_sim' ? 'PAPER SIMULATOR' : 'MT5 DEMO'}
              tone="text-accent-sky"
            />
          </div>
        </div>
      ) : null}

      {/* Latest Verified Demo Trade Report */}
      {latestReport.data && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold text-fg-primary">Latest Demo Trade Report</h2>
          <TradeReportCard report={latestReport.data} />
        </section>
      )}

      {/* Drawdown + Safety State */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <h2 className="text-sm font-semibold text-fg-primary">Drawdown Circuit Breakers</h2>
          {p && policy.data ? (
            <div className="mt-3 space-y-3">
              <BreakerBar label="Daily" value={p.daily_dd_pct} limit={policy.data.daily_dd_limit_pct} />
              <BreakerBar label="Weekly" value={p.weekly_dd_pct} limit={policy.data.weekly_dd_limit_pct} />
              <BreakerBar label="Max" value={p.max_dd_pct} limit={policy.data.max_dd_limit_pct} />
              <p className="text-xs text-fg-secondary">Daily reset at 17:00 America/New_York</p>
            </div>
          ) : (
            <p className="mt-2 text-xs text-fg-muted">
              Awaiting PortfolioSnapshot &amp; RiskPolicy (Phase 3).
            </p>
          )}
        </section>

        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <h2 className="text-sm font-semibold text-fg-primary">Safety State</h2>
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
                <span className="text-fg-secondary">Kill Switch:</span>
                <KillSwitchBadge state={killSwitch.data?.state ?? 'UNKNOWN'} />
              </div>
              {killSwitch.data && (
                <p className="text-fg-secondary">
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
        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <h2 className="mb-2 text-sm font-semibold text-fg-primary">Pending HITL Approvals</h2>
          {approvals.isLoading || approvals.error ? (
            <QueryPanelState
              isLoading={approvals.isLoading}
              error={approvals.error}
              onRetry={() => void approvals.refetch()}
              title="HITL Queue"
            />
          ) : approvals.data && approvals.data.length === 0 ? (
            <EmptyStateCard message="No proposals awaiting approval" />
          ) : (
            <ul className="space-y-2 text-xs">
              {approvals.data?.map((a) => (
                <li
                  key={a.proposal_id}
                  className="flex items-center justify-between rounded border border-hairline bg-canvas px-3 py-2"
                >
                  <span className="flex items-center gap-2 font-medium text-fg-primary">
                    {a.symbol}
                    <SideBadge side={a.side} />
                  </span>
                  <Link
                    to={`?inspect=${a.correlation_id}`}
                    className="text-accent-sky hover:underline"
                  >
                    Review →
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-fg-primary">Open Demo Positions</h2>
            <Link to="/positions" className="text-xs text-accent-sky hover:underline">
              View all →
            </Link>
          </div>
          {positions.isLoading || positions.error ? (
            <QueryPanelState
              isLoading={positions.isLoading}
              error={positions.error}
              onRetry={() => void positions.refetch()}
              title="Open Positions"
            />
          ) : positions.data && positions.data.length === 0 ? (
            <EmptyStateCard message="No open demo positions" />
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-hairline text-fg-secondary">
                <tr>
                  <th className="py-1.5">Pair</th>
                  <th className="py-1.5">Side</th>
                  <th className="py-1.5 text-right">Lots</th>
                  <th className="py-1.5 text-right">P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {positions.data?.slice(0, 5).map((pos) => (
                  <tr
                    key={pos.position_id}
                    className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                  >
                    <td className="py-1.5 font-medium text-fg-primary">{pos.symbol}</td>
                    <td className="py-1.5">
                      <SideBadge side={pos.side} />
                    </td>
                    <td className="py-1.5 text-right font-mono-num text-fg-primary">
                      {pos.remaining_lot}
                    </td>
                    <td className="py-1.5 text-right">
                      <SignedPnl value={pos.unrealized_pnl} ccy={ccy} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>

      {/* Alerts & Recent Risk Verdicts */}
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-fg-primary">Recent Alerts</h2>
            <Link to="/system?tab=alerts" className="text-xs text-accent-sky hover:underline">
              View all →
            </Link>
          </div>
          <QueryPanelState
            isLoading={alerts.isLoading}
            error={alerts.error}
            onRetry={() => void alerts.refetch()}
            title="Alerts"
          />
          {alerts.data && alerts.data.length === 0 ? (
            <EmptyStateCard message="No active alerts" />
          ) : alerts.data && alerts.data.length > 0 ? (
            <ul className="space-y-1.5 text-xs">
              {alerts.data.slice(0, 5).map((al) => (
                <li
                  key={al.id}
                  className="flex items-center justify-between gap-2 border-b border-hairline/60 py-1.5"
                >
                  <span className="truncate text-fg-primary">
                    <span
                      className={`font-semibold ${
                        al.severity === 'CRITICAL'
                          ? 'text-gov-negative'
                          : al.severity === 'WARNING'
                            ? 'text-gov-warning'
                            : 'text-accent-sky'
                      }`}
                    >
                      {al.severity}
                    </span>{' '}
                    · {al.message}
                  </span>
                  <span className="shrink-0 font-mono-num text-fg-secondary">
                    {formatUtcShort(al.created_at_utc)}
                  </span>
                </li>
              ))}
            </ul>
          ) : null}
        </section>

        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-fg-primary">Recent Risk Verdicts</h2>
            <Link to="/risk" className="text-xs text-accent-sky hover:underline">
              Risk Console →
            </Link>
          </div>
          <QueryPanelState
            isLoading={verdicts.isLoading}
            error={verdicts.error}
            onRetry={() => void verdicts.refetch()}
            title="Risk Verdicts"
          />
          {verdicts.data && verdicts.data.items.length === 0 ? (
            <EmptyStateCard message="No risk decisions recorded yet" />
          ) : verdicts.data && verdicts.data.items.length > 0 ? (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-hairline text-fg-secondary">
                <tr>
                  <th className="py-1.5">Time</th>
                  <th className="py-1.5">Pair</th>
                  <th className="py-1.5">Verdict</th>
                  <th className="py-1.5 text-right">Code</th>
                </tr>
              </thead>
              <tbody>
                {verdicts.data.items.slice(0, 5).map((v) => (
                  <tr
                    key={v.decision_id}
                    className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                  >
                    <td className="py-1.5 font-mono-num text-fg-secondary">
                      {formatUtcShort(v.decided_at_utc)}
                    </td>
                    <td className="py-1.5 font-medium text-fg-primary">
                      <span className="inline-flex items-center gap-1.5">
                        {v.symbol}
                        <SideBadge side={v.side} />
                      </span>
                    </td>
                    <td
                      className={`py-1.5 font-semibold ${
                        v.verdict === 'APPROVED' ? 'text-gov-positive' : 'text-gov-negative'
                      }`}
                    >
                      {v.verdict}
                    </td>
                    <td className="py-1.5 text-right font-mono-num text-fg-secondary">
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

function PrimaryKpiCard({
  label,
  value,
  node,
  helper,
}: {
  label: string;
  value?: string;
  node?: React.ReactNode;
  helper?: string;
}) {
  return (
    <div className="rounded-md border border-hairline bg-surface-1 p-4">
      <div className="text-xs font-medium text-fg-secondary">{label}</div>
      <div className="mt-1.5 font-mono-num text-xl font-semibold tracking-tight text-fg-primary">
        {node ?? value}
      </div>
      {helper && <div className="mt-1 text-[11px] text-fg-muted">{helper}</div>}
    </div>
  );
}

function CompactStat({
  label,
  value,
  tone = 'text-fg-primary',
}: {
  label: string;
  value: string;
  tone?: string;
}) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-[11px] font-medium text-fg-muted">{label}</span>
      <span className={`font-mono-num text-xs font-semibold ${tone}`}>{value}</span>
    </div>
  );
}

function BreakerBar({ label, value, limit }: { label: string; value: string; limit: string }) {
  const num = toChartNumber(value);
  const lim = toChartNumber(limit) || 1;
  const ratio = Math.min(100, Math.max(0, (num / lim) * 100));
  const barColor =
    ratio >= 100 ? 'bg-gov-negative' : ratio >= 70 ? 'bg-gov-warning' : 'bg-accent-sky';

  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-fg-secondary">{label}</span>
        <span className="font-mono-num text-fg-primary">
          {value}% / {limit}% {ratio >= 100 ? '⛔ Breaker tripped' : ratio >= 70 ? '⚠ Warning' : ''}
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded bg-canvas">
        <div className={`h-full ${barColor}`} style={{ width: `${ratio}%` }} />
      </div>
    </div>
  );
}
