import type { AlertItem } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface Props {
  alerts: AlertItem[];
  canAck: boolean;
  isSubmitting: boolean;
  onAck: (alertId: string) => void;
}

const SEV_STYLE: Record<AlertItem['severity'], string> = {
  CRITICAL: 'border-gov-negative/55 bg-gov-negative/14 text-kill-armed-fg',
  WARNING: 'border-gov-warning/55 bg-gov-warning/14 text-gov-warning',
  INFO: 'border-accent-sky/45 bg-accent-sky/12 text-accent-sky',
};

export function AlertsFeedPanel({ alerts, canAck, isSubmitting, onAck }: Props) {
  if (alerts.length === 0) {
    return (
      <div className="rounded-md border border-hairline bg-surface-1 p-4 text-xs text-fg-secondary">
        No system alerts recorded.
      </div>
    );
  }

  return (
    <ul className="space-y-2">
      {alerts.map((al) => (
        <li
          key={al.id}
          className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-hairline bg-surface-1 p-3 text-xs"
        >
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${SEV_STYLE[al.severity]}`}
              >
                {al.severity}
              </span>
              <span className="font-mono-num text-fg-secondary">{al.code}</span>
              <span className="font-mono-num text-[11px] text-fg-secondary">
                {formatUtcShort(al.created_at_utc)}
              </span>
            </div>
            <p className="text-fg-primary">{al.message}</p>
          </div>
          {al.acked_by ? (
            <span className="text-[11px] text-gov-positive">Acked by {al.acked_by}</span>
          ) : canAck ? (
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => onAck(al.id)}
              className="rounded border border-hairline bg-surface-2 px-2.5 py-1 text-[11px] text-fg-primary hover:border-accent-sky/60 disabled:opacity-40"
            >
              Acknowledge
            </button>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
