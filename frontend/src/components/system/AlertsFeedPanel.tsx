import type { AlertItem } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface Props {
  alerts: AlertItem[];
  canAck: boolean;
  isSubmitting: boolean;
  onAck: (alertId: string) => void;
}

const SEV_STYLE: Record<AlertItem['severity'], string> = {
  CRITICAL: 'border-[#F85149]/50 bg-[#F85149]/15 text-[#FF7B72]',
  WARNING: 'border-[#D29922]/50 bg-[#D29922]/15 text-[#E3B341]',
  INFO: 'border-[#58A6FF]/40 bg-[#58A6FF]/10 text-[#58A6FF]',
};

export function AlertsFeedPanel({ alerts, canAck, isSubmitting, onAck }: Props) {
  if (alerts.length === 0) {
    return (
      <div className="rounded-md border border-[#2A3444] bg-[#121821] p-4 text-xs text-[#9AA7B4]">
        No system alerts recorded.
      </div>
    );
  }

  return (
    <ul className="space-y-2">
      {alerts.map((al) => (
        <li
          key={al.id}
          className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#2A3444] bg-[#121821] p-3 text-xs"
        >
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${SEV_STYLE[al.severity]}`}>
                {al.severity}
              </span>
              <span className="font-mono-num text-[#9AA7B4]">{al.code}</span>
              <span className="font-mono-num text-[11px] text-[#9AA7B4]">
                {formatUtcShort(al.created_at_utc)}
              </span>
            </div>
            <p className="text-[#E6EDF3]">{al.message}</p>
          </div>
          {al.acked_by ? (
            <span className="text-[11px] text-[#56D364]">Acked by {al.acked_by}</span>
          ) : canAck ? (
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => onAck(al.id)}
              className="rounded border border-[#2A3444] bg-[#1A2230] px-2.5 py-1 text-[11px] text-[#E6EDF3] hover:border-[#58A6FF]/60 disabled:opacity-40"
            >
              Acknowledge
            </button>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
