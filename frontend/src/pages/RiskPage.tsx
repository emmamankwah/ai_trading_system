import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';
import { SideBadge } from '@/components/MarketBadges';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { useRiskPolicy, useRiskVerdicts } from '@/hooks/useDashboardData';

export function RiskPage() {
  const policy = useRiskPolicy();
  const verdicts = useRiskVerdicts();

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-fg-primary">Risk Engine &amp; Compliance Console</h1>
        <span className="inline-flex items-center gap-1.5 rounded border border-hairline bg-surface-1 px-2.5 py-1 text-xs text-fg-secondary">
          <Lock className="h-3.5 w-3.5" aria-hidden="true" />
          Policy Read-Only (No UI Edit)
        </span>
      </div>

      {/* Verdict Ledger (APPROVED and REJECTED) */}
      <section className="rounded-md border border-hairline bg-surface-1 p-4">
        <h2 className="mb-3 text-sm font-semibold text-fg-primary">
          Risk Verdict Ledger (All Approved &amp; Rejected Proposals)
        </h2>
        {verdicts.isLoading || verdicts.error ? (
          <QueryPanelState
            isLoading={verdicts.isLoading}
            error={verdicts.error}
            onRetry={() => void verdicts.refetch()}
            title="Risk Verdicts"
          />
        ) : verdicts.data && verdicts.data.items.length === 0 ? (
          <EmptyStateCard message="No risk decisions recorded yet" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-xs">
              <thead className="border-b border-hairline text-fg-secondary">
                <tr>
                  <th className="py-2 pr-3">Time (UTC)</th>
                  <th className="py-2 pr-3">Pair</th>
                  <th className="py-2 pr-3">Side</th>
                  <th className="py-2 pr-3">Verdict</th>
                  <th className="py-2 pr-3">Primary Code</th>
                  <th className="py-2 pr-3 text-right">Lots</th>
                  <th className="py-2 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody>
                {verdicts.data?.items.map((v) => (
                  <tr
                    key={v.decision_id}
                    className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                  >
                    <td className="py-2 pr-3 font-mono-num text-fg-secondary">{v.decided_at_utc}</td>
                    <td className="py-2 pr-3 font-medium text-fg-primary">{v.symbol}</td>
                    <td className="py-2 pr-3">
                      <SideBadge side={v.side} />
                    </td>
                    <td
                      className={`py-2 pr-3 font-semibold ${
                        v.verdict === 'APPROVED' ? 'text-gov-positive' : 'text-gov-negative'
                      }`}
                    >
                      {v.verdict === 'APPROVED' ? '✓ APPROVED' : '✕ REJECTED'}
                    </td>
                    <td className="py-2 pr-3 font-mono-num text-fg-secondary">
                      {v.primary_code ?? '—'}
                    </td>
                    <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                      {v.approved_lot_size ?? '—'}
                    </td>
                    <td className="py-2 text-right">
                      <Link
                        to={`?inspect=${v.correlation_id}`}
                        className="text-accent-sky hover:underline"
                      >
                        Inspect ↗
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Strictly read-only Risk Policy (zero input/select/textarea elements per T-24) */}
      <section className="rounded-md border border-hairline bg-surface-1 p-4">
        <h2 className="mb-3 text-sm font-semibold text-fg-primary">
          Active Risk Policy (Read-Only · 0.5% = $50.00 / $10,000 Demo)
        </h2>
        {policy.isLoading || policy.error ? (
          <QueryPanelState
            isLoading={policy.isLoading}
            error={policy.error}
            onRetry={() => void policy.refetch()}
            title="Risk Policy"
          />
        ) : policy.data ? (
          <dl className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <dt className="text-fg-secondary">Policy Version</dt>
              <dd className="font-mono-num font-semibold text-fg-primary">
                {policy.data.policy_version_id}
              </dd>
            </div>
            <div>
              <dt className="text-fg-secondary">Approved By Human</dt>
              <dd className="font-semibold text-gov-positive">✓ {policy.data.approved_by_human}</dd>
            </div>
            <div>
              <dt className="text-fg-secondary">Effective From</dt>
              <dd className="font-mono-num text-fg-primary">{policy.data.effective_from_utc}</dd>
            </div>
            {policy.data.limits.map((lim) => (
              <div key={lim.key}>
                <dt className="text-fg-secondary">{lim.label}</dt>
                <dd className="font-mono-num text-fg-primary">
                  {String(lim.value)} {lim.unit}
                </dd>
              </div>
            ))}
          </dl>
        ) : null}
      </section>
    </div>
  );
}
