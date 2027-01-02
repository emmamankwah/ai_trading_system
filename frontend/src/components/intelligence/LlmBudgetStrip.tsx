import type { LlmBudgetStatus, LlmUsageSummary } from '@/types/domain';

interface LlmBudgetStripProps {
  budget: LlmBudgetStatus | undefined;
  usage: LlmUsageSummary | undefined;
}

export function LlmBudgetStrip({ budget, usage }: LlmBudgetStripProps) {
  return (
    <section className="grid gap-3 rounded-md border border-hairline bg-surface-1 p-3 text-xs sm:grid-cols-4">
      <div>
        <div className="text-[11px] text-fg-secondary">Runtime LLM</div>
        <div className="font-semibold text-accent-sky">
          {budget?.runtime_llm_enabled ? 'ENABLED' : 'OFF (Phase 1–4)'}
        </div>
      </div>
      <div>
        <div className="text-[11px] text-fg-secondary">Circuit Breaker</div>
        <div className="font-semibold text-gov-positive">{budget?.circuit_state ?? 'NORMAL'}</div>
      </div>
      <div>
        <div className="text-[11px] text-fg-secondary">Daily Spend / Cap</div>
        <div className="font-mono-num font-semibold text-fg-primary">
          ${budget?.daily_spend_usd ?? '0.00'} / ${budget?.daily_cap_usd ?? '0.00'}
        </div>
      </div>
      <div>
        <div className="text-[11px] text-fg-secondary">Tier-0 Explanations</div>
        <div className="font-mono-num font-semibold text-fg-primary">
          {usage?.tier0_template_explanations ?? 0} ($0)
        </div>
      </div>
    </section>
  );
}
