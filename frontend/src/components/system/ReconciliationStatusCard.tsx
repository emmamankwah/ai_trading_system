import type { SystemHealth } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface Props {
  reconciliation: SystemHealth['reconciliation'] | undefined;
}

export function ReconciliationStatusCard({ reconciliation }: Props) {
  const status = reconciliation?.status ?? 'NEVER';
  const style =
    status === 'OK'
      ? 'text-[#3FB950] border-[#3FB950]/40'
      : status === 'MISMATCH'
        ? 'text-[#F85149] border-[#F85149]/50'
        : 'text-[#9AA7B4] border-[#2A3444]';

  return (
    <section className={`rounded-md border bg-[#121821] p-4 text-xs ${style}`}>
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-[#E6EDF3]">Broker Reconciliation</h2>
        <span className="font-mono-num font-semibold">{status}</span>
      </div>
      <p className="mt-1 text-[#9AA7B4]">
        Last run: {formatUtcShort(reconciliation?.last_run_utc)} UTC
      </p>
    </section>
  );
}
