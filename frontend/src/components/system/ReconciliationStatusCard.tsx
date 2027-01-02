import type { SystemHealth } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface Props {
  reconciliation: SystemHealth['reconciliation'] | undefined;
}

export function ReconciliationStatusCard({ reconciliation }: Props) {
  const status = reconciliation?.status ?? 'NEVER';
  const style =
    status === 'OK'
      ? 'text-gov-positive border-gov-positive/45'
      : status === 'MISMATCH'
        ? 'text-gov-negative border-gov-negative/55'
        : 'text-fg-secondary border-hairline';

  return (
    <section className={`rounded-md border bg-surface-1 p-4 text-xs ${style}`}>
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-fg-primary">Broker Reconciliation</h2>
        <span className="font-mono-num font-semibold">{status}</span>
      </div>
      <p className="mt-1 text-fg-secondary">
        Last run: {formatUtcShort(reconciliation?.last_run_utc)} UTC
      </p>
    </section>
  );
}
