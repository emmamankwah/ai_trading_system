import { EmptyStateCard } from '@/components/StatePanel';

export function IntelligencePage() {
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-[#E6EDF3]">AI &amp; Multi-Agent Monitor</h1>
        <span className="rounded border border-[#58A6FF]/40 bg-[#58A6FF]/10 px-2.5 py-1 text-xs font-medium text-[#58A6FF]">
          Runtime LLM agents disabled (Phase 5)
        </span>
      </div>

      <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
        <h2 className="mb-2 text-sm font-semibold text-[#E6EDF3]">
          Decision Pipeline (No Self-Approval)
        </h2>
        <p className="text-xs text-[#9AA7B4]">
          Candle → Technical → Fundamental → ML → Strategy Proposal → Independent Evaluator (
          <code>evaluator_id != strategy_id</code>) → Deterministic Risk Engine → Order → Fill
        </p>
      </section>

      <EmptyStateCard
        message="Agent Monitor awaiting Phase 5/6 intelligence & telemetry endpoints"
        detail="ML predictions, StrategyProposals, StrategyEvaluations, and LLM budget status are inactive in Phases 1–4 (RUNTIME_LLM_ENABLED=false, $0 runtime LLM spend)."
      />
    </div>
  );
}
