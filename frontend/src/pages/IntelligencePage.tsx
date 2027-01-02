import { HitlApprovalQueue } from '@/components/intelligence/HitlApprovalQueue';
import { LlmBudgetStrip } from '@/components/intelligence/LlmBudgetStrip';
import { SignalCard } from '@/components/intelligence/SignalCard';
import { SignalPipelineStepper } from '@/components/intelligence/SignalPipelineStepper';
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
        <h1 className="text-lg font-semibold text-fg-primary">AI &amp; Multi-Agent Monitor</h1>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded border border-hairline bg-surface-2 px-2.5 py-1 text-fg-primary">
            Mode: {status.data?.automation_mode === 'auto' ? 'DEMO AUTO' : 'DEMO SEMI-AUTO'}
          </span>
          <span className="rounded border border-accent-sky/45 bg-accent-sky/12 px-2.5 py-1 font-medium text-accent-sky">
            ML: {status.data?.ml_model_version ?? 'TA-only (no model)'}
          </span>
        </div>
      </div>

      <section className="space-y-2 rounded-md border border-hairline bg-surface-1 p-4">
        <h2 className="text-sm font-semibold text-fg-primary">
          Decision Pipeline (No Self-Approval)
        </h2>
        <SignalPipelineStepper activeStage={signals.data?.items.length ? 4 : 0} />
      </section>

      <LlmBudgetStrip budget={budget.data} usage={usage.data} />

      <section className="space-y-2.5">
        <h2 className="text-sm font-semibold text-fg-primary">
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
        <h2 className="text-sm font-semibold text-fg-primary">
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
