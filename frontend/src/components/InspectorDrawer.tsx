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
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/50" />
        <Dialog.Content className="fixed inset-y-0 right-0 z-50 w-full max-w-[480px] overflow-y-auto border-l border-hairline bg-surface-1 p-5 shadow-2xl">
          <div className="flex items-center justify-between border-b border-hairline pb-3">
            <div>
              <Dialog.Title className="text-sm font-semibold text-fg-primary">
                Correlation Inspector
              </Dialog.Title>
              <Dialog.Description className="mt-0.5 font-mono-num text-xs text-fg-secondary">
                {rawId}
              </Dialog.Description>
            </div>
            <button
              type="button"
              onClick={close}
              aria-label="Close inspector"
              className="rounded p-1 text-fg-secondary hover:bg-surface-2 hover:text-fg-primary"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="mt-4 space-y-4">
            {report.data && <TradeReportDetailPanel report={report.data} />}
            {signal.data && !report.data && (
              <section className="rounded border border-hairline bg-canvas p-3 text-xs">
                <div className="font-semibold text-fg-primary">
                  Signal: {signal.data.symbol} {signal.data.action} ({signal.data.confidence})
                </div>
                {signal.data.explanation && (
                  <p className="mt-1 text-fg-secondary">{signal.data.explanation.summary}</p>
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
              <p className="text-xs text-fg-secondary">
                No audit events recorded for this correlation id.
              </p>
            )}
            {audit.data && audit.data.items.length > 0 && (
              <ul className="space-y-2">
                {audit.data.items.map((ev) => (
                  <li
                    key={ev.seq_id}
                    className="rounded border border-hairline bg-canvas p-3 text-xs"
                  >
                    <div className="flex items-center justify-between text-fg-secondary">
                      <span className="font-semibold text-fg-primary">{ev.event_type}</span>
                      <span className="font-mono-num">{ev.occurred_at_utc}</span>
                    </div>
                    <div className="mt-1 text-fg-secondary">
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
