import { HitlApprovalQueue } from '@/components/intelligence/HitlApprovalQueue';
import { LlmBudgetStrip } from '@/components/intelligence/LlmBudgetStrip';
import { SignalCard } from '@/components/intelligence/SignalCard';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import {
  useHitlApprovals,
  useIntelligenceStatus,
  useLlmBudgetStatus,
  useLlmUsageSummary,
  useSessionMe,
  useSignals,
} from '@/hooks/useDashboardData';
import { useHitlDecisionMutation } from '@/hooks/useTradingMutations';

export function IntelligencePage() {
  const status = useIntelligenceStatus();
  const signals = useSignals(50);
  const approvals = useHitlApprovals();
  const budget = useLlmBudgetStatus();
  const usage = useLlmUsageSummary();
  const session = useSessionMe();
  const decisionMut = useHitlDecisionMutation();

  const isOperator = session.data?.role === 'operator';

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-[#E6EDF3]">AI &amp; Multi-Agent Monitor</h1>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded border border-[#2A3444] bg-[#1A2230] px-2.5 py-1 text-[#E6EDF3]">
            Mode: {status.data?.automation_mode === 'auto' ? 'DEMO AUTO' : 'DEMO SEMI-AUTO'}
          </span>
          <span className="rounded border border-[#58A6FF]/40 bg-[#58A6FF]/10 px-2.5 py-1 font-medium text-[#58A6FF]">
            ML: {status.data?.ml_model_version ?? 'TA-only (no model)'}
          </span>
        </div>
      </div>

      <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
        <h2 className="mb-1.5 text-sm font-semibold text-[#E6EDF3]">
          Decision Pipeline (No Self-Approval)
        </h2>
        <p className="text-xs text-[#9AA7B4]">
          Candle → Technical + Fundamental + ML → Strategy Proposal → Independent Evaluator (
          <code>evaluator_id != strategy_id</code>) → Deterministic Risk Engine → Ed25519 Token →
          Order
        </p>
      </section>

      <LlmBudgetStrip budget={budget.data} usage={usage.data} />

      <section className="space-y-2.5">
        <h2 className="text-sm font-semibold text-[#E6EDF3]">
          Pending HITL Approvals ({approvals.data?.length ?? 0})
        </h2>
        <HitlApprovalQueue
          approvals={approvals.data ?? []}
          canDecide={isOperator}
          isSubmitting={decisionMut.isPending}
          onDecision={(proposalId, decision) => decisionMut.mutate({ proposalId, decision })}
        />
      </section>

      <section className="space-y-2.5">
        <h2 className="text-sm font-semibold text-[#E6EDF3]">
          Recent Hybrid Signals ({signals.data?.items.length ?? 0})
        </h2>
        {signals.isLoading || signals.error ? (
          <QueryPanelState
            isLoading={signals.isLoading}
            error={signals.error}
            onRetry={() => void signals.refetch()}
            title="Hybrid Signals"
          />
        ) : signals.data && signals.data.items.length === 0 ? (
          <EmptyStateCard
            message="No hybrid signals generated yet"
            detail="Signals appear here automatically as completed M15/H1 candles are analyzed by the deterministic TA, Fundamental, and ML pipeline."
          />
        ) : (
          <div className="space-y-3">
            {signals.data?.items.map((sig) => (
              <SignalCard key={sig.correlation_id} signal={sig} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
