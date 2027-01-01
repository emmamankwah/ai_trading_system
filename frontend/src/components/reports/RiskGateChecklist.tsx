import type { TradeRiskAudit } from '@/types/domain';

interface Props {
  riskAudit: TradeRiskAudit;
}

export function RiskGateChecklist({ riskAudit }: Props) {
  return (
    <section className="space-y-2.5 rounded-md border border-[#2A3444] bg-[#0B0F14] p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-[#E6EDF3]">Risk Engine Gates 0–9</h3>
        <span className="font-mono-num text-[11px] text-[#E6EDF3]">
          Budget: ${riskAudit.risk_budget_usd} ({riskAudit.risk_per_trade_pct}%) ·{' '}
          {riskAudit.approved_lots} lots
        </span>
      </div>

      <table className="w-full text-left text-[11px]">
        <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
          <tr>
            <th className="py-1">Gate</th>
            <th className="py-1">Rule</th>
            <th className="py-1">Status</th>
            <th className="py-1 text-right">Observed / Limit</th>
          </tr>
        </thead>
        <tbody>
          {riskAudit.rule_checks.map((g) => (
            <tr key={`${g.gate}-${g.rule}`} className="border-b border-[#2A3444]/50">
              <td className="py-1 font-mono-num text-[#9AA7B4]">G{g.gate}</td>
              <td className="py-1 text-[#E6EDF3]">{g.rule}</td>
              <td className={`py-1 font-semibold ${g.passed ? 'text-[#56D364]' : 'text-[#F85149]'}`}>
                {g.passed ? 'PASS' : 'FAIL'}
              </td>
              <td className="py-1 text-right font-mono-num text-[#9AA7B4]">
                {g.observed ?? '—'} / {g.limit ?? '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
