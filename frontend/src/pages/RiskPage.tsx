import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { useRiskPolicy, useRiskVerdicts } from '@/hooks/useDashboardData';

export function RiskPage() {
  const policy = useRiskPolicy();
  const verdicts = useRiskVerdicts();

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-[#E6EDF3]">Risk Engine &amp; Compliance Console</h1>
        <span className="inline-flex items-center gap-1.5 rounded border border-[#2A3444] bg-[#121821] px-2.5 py-1 text-xs text-[#9AA7B4]">
          <Lock className="h-3.5 w-3.5" aria-hidden="true" />
          Policy Read-Only (No UI Edit)
        </span>
      </div>

      {/* Verdict Ledger (APPROVED and REJECTED) */}
      <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
        <h2 className="mb-3 text-sm font-semibold text-[#E6EDF3]">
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
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
              <tr>
                <th className="py-2">Time (UTC)</th>
                <th className="py-2">Pair</th>
                <th className="py-2">Side</th>
                <th className="py-2">Verdict</th>
                <th className="py-2">Primary Code</th>
                <th className="py-2 text-right">Lots</th>
                <th className="py-2 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody>
              {verdicts.data?.items.map((v) => (
                <tr key={v.decision_id} className="border-b border-[#2A3444]/60">
                  <td className="py-2 font-mono-num text-[#9AA7B4]">{v.decided_at_utc}</td>
                  <td className="py-2 font-medium">{v.symbol}</td>
                  <td className="py-2">{v.side}</td>
                  <td
                    className={`py-2 font-semibold ${
                      v.verdict === 'APPROVED' ? 'text-[#3FB950]' : 'text-[#F85149]'
                    }`}
                  >
                    {v.verdict === 'APPROVED' ? '✓ APPROVED' : '✕ REJECTED'}
                  </td>
                  <td className="py-2 font-mono-num">{v.primary_code ?? '—'}</td>
                  <td className="py-2 text-right font-mono-num">
                    {v.approved_lot_size ?? '—'}
                  </td>
                  <td className="py-2 text-right">
                    <Link
                      to={`?inspect=${v.correlation_id}`}
                      className="text-[#58A6FF] hover:underline"
                    >
                      Inspect ↗
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {/* Strictly read-only Risk Policy (zero input/select/textarea elements per T-24) */}
      <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
        <h2 className="mb-3 text-sm font-semibold text-[#E6EDF3]">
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
              <dt className="text-[#9AA7B4]">Policy Version</dt>
              <dd className="font-mono-num font-semibold">{policy.data.policy_version_id}</dd>
            </div>
            <div>
              <dt className="text-[#9AA7B4]">Approved By Human</dt>
              <dd className="font-semibold text-[#3FB950]">✓ {policy.data.approved_by_human}</dd>
            </div>
            <div>
              <dt className="text-[#9AA7B4]">Effective From</dt>
              <dd className="font-mono-num">{policy.data.effective_from_utc}</dd>
            </div>
            {policy.data.limits.map((lim) => (
              <div key={lim.key}>
                <dt className="text-[#9AA7B4]">{lim.label}</dt>
                <dd className="font-mono-num">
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
