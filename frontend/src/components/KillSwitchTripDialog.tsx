import { useEffect, useState } from 'react';
import * as AlertDialog from '@radix-ui/react-alert-dialog';
import { useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Copy, ShieldAlert, Terminal } from 'lucide-react';
import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/stores/appStore';
import type { KillSwitchStatus } from '@/types/domain';

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  currentState: KillSwitchStatus | undefined;
  openPositionsCount: number;
}

const PRESET_REASONS = [
  'Operator manual halt',
  'Abnormal spread or feed anomaly',
  'Suspected strategy misbehaviour',
  'Maintenance / end of session',
];

export function KillSwitchTripDialog({
  open,
  onOpenChange,
  currentState,
  openPositionsCount,
}: Props) {
  const queryClient = useQueryClient();
  const announceAssertive = useAppStore((s) => s.announceAssertive);
  const pushToast = useAppStore((s) => s.pushToast);

  const [flatten, setFlatten] = useState(false);
  const [reason, setReason] = useState(PRESET_REASONS[0] ?? 'Operator manual halt');
  const [note, setNote] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [idempotencyKey, setIdempotencyKey] = useState('');
  const [failureOpen, setFailureOpen] = useState(false);
  const [failureDetail, setFailureDetail] = useState('');

  // Reset flatten checkbox to OFF every time dialog opens (ADR-001 §4 & spec §6.2)
  useEffect(() => {
    if (open) {
      setFlatten(false);
      setReason(PRESET_REASONS[0] ?? 'Operator manual halt');
      setNote('');
      setIdempotencyKey(crypto.randomUUID());
    }
  }, [open]);

  async function submitTrip() {
    if (submitting) return;
    setSubmitting(true);
    const targetState = flatten ? 'EMERGENCY_FLATTEN' : 'HALT_NEW_ENTRIES';
    const fullReason = note.trim() ? `${reason}: ${note.trim()}` : reason;

    try {
      const updated = await apiFetch<KillSwitchStatus>('/api/v1/safety/kill-switch/trip', {
        method: 'POST',
        idempotencyKey,
        producerPhase: 'Phase 1',
        body: {
          target_state: targetState,
          flatten,
          reason: fullReason,
        },
      });
      queryClient.setQueryData(['safety', 'killSwitch'], updated);
      announceAssertive(`Trading halted: ${updated.state}. Reason: ${fullReason}`);
      pushToast({
        tone: 'warning',
        title: `Kill switch set to ${updated.state}`,
        detail: fullReason,
      });
      onOpenChange(false);
      setFailureOpen(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to confirm kill switch trip';
      setFailureDetail(msg);
      setFailureOpen(true);
      announceAssertive('CRITICAL: Kill switch trip not confirmed by server. Use CLI fallback.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <AlertDialog.Root open={open} onOpenChange={onOpenChange}>
        <AlertDialog.Portal>
          <AlertDialog.Overlay className="fixed inset-0 z-50 bg-black/75" />
          <AlertDialog.Content className="fixed top-1/2 left-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-md border border-gov-negative/55 bg-surface-1 p-6 shadow-2xl">
            <div className="flex items-center gap-2 text-gov-negative">
              <ShieldAlert className="h-5 w-5" aria-hidden="true" />
              <AlertDialog.Title className="text-base font-semibold text-fg-primary">
                Emergency Kill Switch — Halt Demo Trading
              </AlertDialog.Title>
            </div>
            <AlertDialog.Description className="mt-2 text-xs text-fg-secondary">
              Current state:{' '}
              <span className="font-mono-num font-semibold text-fg-primary">
                {currentState?.state ?? 'UNKNOWN'}
              </span>{' '}
              · Open demo positions:{' '}
              <span className="font-mono-num font-semibold text-fg-primary">
                {openPositionsCount}
              </span>
            </AlertDialog.Description>

            <div className="mt-4 rounded border border-gov-warning/45 bg-gov-warning/12 p-3 text-xs text-fg-primary">
              All pending entry orders <strong>WILL be cancelled</strong> and new orders blocked
              immediately.
            </div>

            <label className="mt-4 flex cursor-pointer items-start gap-2.5 rounded border border-hairline bg-surface-2 p-3 text-sm">
              <input
                type="checkbox"
                checked={flatten}
                onChange={(e) => setFlatten(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-kill-bg"
              />
              <div>
                <div className="font-medium text-fg-primary">
                  Also flatten all open demo positions (EMERGENCY_FLATTEN)
                </div>
                <div className="text-xs text-fg-secondary">
                  Unchecked by default: leaves existing positions protected by broker SL/TP.
                </div>
              </div>
            </label>

            <div className="mt-4 space-y-2">
              <label className="block text-xs font-medium text-fg-secondary">
                Reason
                <select
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  className="mt-1 w-full rounded border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary"
                >
                  {PRESET_REASONS.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-xs font-medium text-fg-secondary">
                Optional note
                <input
                  type="text"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Additional context for audit log..."
                  className="mt-1 w-full rounded border border-hairline bg-canvas px-3 py-1.5 text-sm text-fg-primary placeholder:text-fg-muted"
                />
              </label>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <AlertDialog.Cancel asChild>
                <button
                  type="button"
                  disabled={submitting}
                  className="rounded border border-hairline bg-surface-2 px-4 py-2 text-sm font-medium text-fg-primary hover:bg-hairline"
                >
                  Cancel
                </button>
              </AlertDialog.Cancel>
              <button
                type="button"
                disabled={submitting}
                onClick={() => void submitTrip()}
                className="rounded bg-kill-bg px-4 py-2 text-sm font-semibold text-on-kill hover:bg-kill-bg-hover disabled:opacity-60"
              >
                {submitting
                  ? 'Confirming halt...'
                  : flatten
                    ? 'Confirm EMERGENCY FLATTEN'
                    : 'Confirm HALT NEW ENTRIES'}
              </button>
            </div>
          </AlertDialog.Content>
        </AlertDialog.Portal>
      </AlertDialog.Root>

      <AlertDialog.Root open={failureOpen} onOpenChange={setFailureOpen}>
        <AlertDialog.Portal>
          <AlertDialog.Overlay className="fixed inset-0 z-50 bg-black/80" />
          <AlertDialog.Content className="fixed top-1/2 left-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-md border-2 border-gov-negative bg-surface-1 p-6 shadow-2xl">
            <div className="flex items-center gap-2 text-gov-negative">
              <AlertTriangle className="h-5 w-5" aria-hidden="true" />
              <AlertDialog.Title className="text-base font-bold text-gov-negative">
                KILL SWITCH NOT CONFIRMED
              </AlertDialog.Title>
            </div>
            <AlertDialog.Description className="mt-2 text-sm text-fg-primary">
              The server did not confirm the halt request ({failureDetail}). Use the out-of-band CLI
              or OS sentinel immediately:
            </AlertDialog.Description>

            <div className="mt-3 rounded border border-hairline bg-canvas p-3 font-mono-num text-xs text-fg-primary">
              <div className="mb-1 flex items-center justify-between text-fg-secondary">
                <span className="inline-flex items-center gap-1">
                  <Terminal className="h-3.5 w-3.5" aria-hidden="true" /> Out-of-band CLI fallback
                </span>
                <button
                  type="button"
                  onClick={() => void navigator.clipboard?.writeText('python scripts/kill_switch.py --trip')}
                  className="inline-flex items-center gap-1 text-accent-sky hover:underline"
                >
                  <Copy className="h-3 w-3" aria-hidden="true" /> Copy
                </button>
              </div>
              <code>python scripts/kill_switch.py --trip</code>
              <div className="mt-2 text-[11px] text-fg-secondary">
                OS Sentinel: <code>C:\ProgramData\ai_forex\KILL_SWITCH.LOCK</code>
              </div>
            </div>

            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setFailureOpen(false)}
                className="rounded border border-hairline bg-surface-2 px-3 py-2 text-xs font-medium text-fg-primary hover:bg-hairline"
              >
                I have used the CLI fallback
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => void submitTrip()}
                className="rounded bg-kill-bg px-4 py-2 text-xs font-semibold text-on-kill hover:bg-kill-bg-hover"
              >
                Retry API Trip
              </button>
            </div>
          </AlertDialog.Content>
        </AlertDialog.Portal>
      </AlertDialog.Root>
    </>
  );
}
