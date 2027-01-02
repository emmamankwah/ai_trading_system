import { SideBadge } from '@/components/MarketBadges';
import type { HitlApproval } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface HitlApprovalQueueProps {
  approvals: HitlApproval[];
  canDecide: boolean;
  isSubmitting: boolean;
  onDecision: (proposalId: string, decision: 'APPROVE' | 'REJECT') => void;
}

export function HitlApprovalQueue({
  approvals,
  canDecide,
  isSubmitting,
  onDecision,
}: HitlApprovalQueueProps) {
  if (approvals.length === 0) {
    return (
      <div className="rounded-md border border-hairline bg-surface-1 p-4 text-xs text-fg-secondary">
        No pending DEMO SEMI-AUTO proposals awaiting operator approval.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {approvals.map((item) => (
        <div
          key={item.proposal_id}
          className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-gov-warning/50 bg-surface-2 p-4"
        >
          <div className="space-y-1 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-fg-primary">{item.symbol}</span>
              <SideBadge side={item.side} />
              <span className="rounded border border-gov-warning/45 bg-gov-warning/14 px-1.5 py-0.5 text-[11px] font-medium text-gov-warning">
                Awaiting HITL
              </span>
            </div>
            <div className="font-mono-num text-fg-secondary">
              Ref {item.entry_price_ref} | SL {item.proposed_sl} | TP {item.proposed_tp}
            </div>
            <div className="font-mono-num text-[11px] text-fg-secondary">
              Expires: {formatUtcShort(item.expires_at_utc)}
            </div>
          </div>

          {canDecide ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={isSubmitting}
                onClick={() => onDecision(item.proposal_id, 'REJECT')}
                className="rounded border border-gov-negative/55 bg-gov-negative/12 px-3 py-1.5 text-xs font-medium text-kill-armed-fg hover:bg-kill-bg hover:text-on-kill disabled:opacity-40"
              >
                Reject
              </button>
              <button
                type="button"
                disabled={isSubmitting}
                onClick={() => onDecision(item.proposal_id, 'APPROVE')}
                className="rounded border border-gov-positive/55 bg-gov-positive/14 px-3 py-1.5 text-xs font-semibold text-gov-positive hover:bg-gov-positive/24 disabled:opacity-40"
              >
                Approve (Re-run Risk)
              </button>
            </div>
          ) : (
            <span className="text-[11px] text-fg-secondary">Operator role required to decide</span>
          )}
        </div>
      ))}
    </div>
  );
}
