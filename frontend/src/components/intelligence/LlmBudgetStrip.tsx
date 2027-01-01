import type { LlmBudgetStatus, LlmUsageSummary } from '@/types/domain';

interface LlmBudgetStripProps {
  budget: LlmBudgetStatus | undefined;
  usage: LlmUsageSummary | undefined;
}

export function LlmBudgetStrip({ budget, usage }: LlmBudgetStripProps) {
  return (
    <section className="grid gap-3 rounded-md border border-[#2A3444] bg-[#121821] p-3 text-xs sm:grid-cols-4">
      <div>
        <div className="text-[10px] text-[#9AA7B4]">Runtime LLM</div>
        <div className="font-semibold text-[#58A6FF]">
          {budget?.runtime_llm_enabled ? 'ENABLED' : 'OFF (Phase 1–4)'}
        </div>
      </div>
      <div>
        <div className="text-[10px] text-[#9AA7B4]">Circuit Breaker</div>
        <div className="font-semibold text-[#56D364]">{budget?.circuit_state ?? 'NORMAL'}</div>
      </div>
      <div>
        <div className="text-[10px] text-[#9AA7B4]">Daily Spend / Cap</div>
        <div className="font-mono-num font-semibold text-[#E6EDF3]">
          ${budget?.daily_spend_usd ?? '0.00'} / ${budget?.daily_cap_usd ?? '0.00'}
        </div>
      </div>
      <div>
        <div className="text-[10px] text-[#9AA7B4]">Tier-0 Explanations</div>
        <div className="font-mono-num font-semibold text-[#E6EDF3]">
          {usage?.tier0_template_explanations ?? 0} ($0)
        </div>
      </div>
    </section>
  );
}
