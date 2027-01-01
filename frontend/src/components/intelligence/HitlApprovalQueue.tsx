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
      <div className="rounded-md border border-[#2A3444] bg-[#121821] p-4 text-xs text-[#9AA7B4]">
        No pending DEMO SEMI-AUTO proposals awaiting operator approval.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {approvals.map((item) => (
        <div
          key={item.proposal_id}
          className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[#D29922]/50 bg-[#1A2230] p-4"
        >
          <div className="space-y-1 text-xs">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-[#E6EDF3]">
                {item.symbol} {item.side}
              </span>
              <span className="rounded bg-[#D29922]/20 px-1.5 py-0.5 text-[10px] font-medium text-[#E3B341]">
                Awaiting HITL
              </span>
            </div>
            <div className="font-mono-num text-[#9AA7B4]">
              Ref {item.entry_price_ref} | SL {item.proposed_sl} | TP {item.proposed_tp}
            </div>
            <div className="font-mono-num text-[11px] text-[#9AA7B4]">
              Expires: {formatUtcShort(item.expires_at_utc)}
            </div>
          </div>

          {canDecide ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={isSubmitting}
                onClick={() => onDecision(item.proposal_id, 'REJECT')}
                className="rounded border border-[#F85149]/50 bg-[#F85149]/10 px-3 py-1.5 text-xs font-medium text-[#FF7B72] disabled:opacity-40"
              >
                Reject
              </button>
              <button
                type="button"
                disabled={isSubmitting}
                onClick={() => onDecision(item.proposal_id, 'APPROVE')}
                className="rounded border border-[#2EA043]/60 bg-[#2EA043]/20 px-3 py-1.5 text-xs font-semibold text-[#56D364] disabled:opacity-40"
              >
                Approve (Re-run Risk)
              </button>
            </div>
          ) : (
            <span className="text-[11px] text-[#9AA7B4]">Operator role required to decide</span>
          )}
        </div>
      ))}
    </div>
  );
}
