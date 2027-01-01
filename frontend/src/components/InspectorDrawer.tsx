import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import * as Dialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { TradeReportDetailPanel } from '@/components/reports';
import { QueryPanelState } from '@/components/StatePanel';
import { useAuditEvents, useSignalDetail, useTradeReportDetail } from '@/hooks/useDashboardData';
import { useAppStore } from '@/stores/appStore';
import { UUID_REGEX } from '@/types/domain';

export function InspectorDrawer() {
  const [searchParams, setSearchParams] = useSearchParams();
  const pushToast = useAppStore((s) => s.pushToast);
  const rawId = searchParams.get('inspect');
  const isValid = rawId ? UUID_REGEX.test(rawId) : false;

  useEffect(() => {
    if (rawId && !isValid) {
      pushToast({ tone: 'warning', title: 'Invalid correlation id' });
      const next = new URLSearchParams(searchParams);
      next.delete('inspect');
      setSearchParams(next, { replace: true });
    }
  }, [rawId, isValid, pushToast, searchParams, setSearchParams]);

  const audit = useAuditEvents(isValid ? rawId : null);
  const signal = useSignalDetail(isValid ? rawId : null);
  const report = useTradeReportDetail(isValid ? rawId : null);

  function close() {
    const next = new URLSearchParams(searchParams);
    next.delete('inspect');
    setSearchParams(next);
  }

  return (
    <Dialog.Root open={Boolean(rawId && isValid)} onOpenChange={(o) => !o && close()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/40" />
        <Dialog.Content className="fixed top-12 right-0 bottom-0 z-50 w-full max-w-[480px] overflow-y-auto border-l border-[#2A3444] bg-[#121821] p-5 shadow-2xl">
          <div className="flex items-center justify-between border-b border-[#2A3444] pb-3">
            <div>
              <Dialog.Title className="text-sm font-semibold text-[#E6EDF3]">
                Correlation Inspector
              </Dialog.Title>
              <p className="mt-0.5 font-mono-num text-xs text-[#9AA7B4]">{rawId}</p>
            </div>
            <button
              type="button"
              onClick={close}
              aria-label="Close inspector"
              className="rounded p-1 text-[#9AA7B4] hover:bg-[#1A2230] hover:text-[#E6EDF3]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="mt-4 space-y-4">
            {report.data && <TradeReportDetailPanel report={report.data} />}
            {signal.data && !report.data && (
              <section className="rounded border border-[#2A3444] bg-[#0B0F14] p-3 text-xs">
                <div className="font-semibold text-[#E6EDF3]">
                  Signal: {signal.data.symbol} {signal.data.action} ({signal.data.confidence})
                </div>
                {signal.data.explanation && (
                  <p className="mt-1 text-[#9AA7B4]">{signal.data.explanation.summary}</p>
                )}
              </section>
            )}
            <QueryPanelState
              isLoading={audit.isLoading}
              error={audit.error}
              onRetry={() => void audit.refetch()}
              title="Signal & Audit Trace"
            />
            {audit.data && audit.data.items.length === 0 && (
              <p className="text-xs text-[#9AA7B4]">
                No audit events recorded for this correlation id.
              </p>
            )}
            {audit.data && audit.data.items.length > 0 && (
              <ul className="space-y-2">
                {audit.data.items.map((ev) => (
                  <li
                    key={ev.seq_id}
                    className="rounded border border-[#2A3444] bg-[#0B0F14] p-3 text-xs"
                  >
                    <div className="flex items-center justify-between text-[#9AA7B4]">
                      <span className="font-semibold text-[#E6EDF3]">{ev.event_type}</span>
                      <span className="font-mono-num">{ev.occurred_at_utc}</span>
                    </div>
                    <div className="mt-1 text-[#9AA7B4]">
                      {ev.actor_zone} · {ev.entity_type}:{ev.entity_id}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
