import { useEffect, useState } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Lock, ShieldCheck, XCircle } from 'lucide-react';
import { useRearmPreflight } from '@/hooks/useDashboardData';
import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/stores/appStore';
import type { KillSwitchStatus } from '@/types/domain';

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const REQUIRED_PHRASE = 'RE-ARM DEMO TRADING';

export function KillSwitchRearmDialog({ open, onOpenChange }: Props) {
  const queryClient = useQueryClient();
  const announcePolite = useAppStore((s) => s.announcePolite);
  const pushToast = useAppStore((s) => s.pushToast);

  const preflight = useRearmPreflight(open);
  const [gate, setGate] = useState<1 | 2>(1);
  const [note, setNote] = useState('');
  const [phrase, setPhrase] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState('');

  useEffect(() => {
    if (open) {
      setGate(1);
      setNote('');
      setPhrase('');
      setPassword('');
      setErrorMsg(null);
      setIdempotencyKey(crypto.randomUUID());
    } else {
      setPassword('');
    }
  }, [open]);

  // If Gate 1 fails while in Gate 2, return to Gate 1 automatically (spec §6.3)
  useEffect(() => {
    if (gate === 2 && preflight.data && !preflight.data.all_passed) {
      setGate(1);
      setErrorMsg('A pre-flight check failed. Resolve all Gate 1 checks before re-arming.');
    }
  }, [gate, preflight.data]);

  const canSubmitGate2 =
    note.trim().length >= 20 &&
    phrase === REQUIRED_PHRASE &&
    password.length > 0 &&
    Boolean(preflight.data?.all_passed) &&
    !submitting;

  async function handleRearm() {
    if (!canSubmitGate2 || !preflight.data) return;
    setSubmitting(true);
    setErrorMsg(null);
    const pwd = password;
    setPassword(''); // Clear immediately on submit (Security P1-3)

    try {
      // Single-use step-up re-auth
      await apiFetch('/api/v1/auth/reauth', {
        method: 'POST',
        body: { password: pwd },
        producerPhase: 'Phase 6',
      });
      const updated = await apiFetch<KillSwitchStatus>('/api/v1/safety/kill-switch/rearm', {
        method: 'POST',
        idempotencyKey,
        producerPhase: 'Phase 1',
        body: {
          note: note.trim(),
          phrase,
          preflight_evaluated_at: preflight.data.evaluated_at_utc,
        },
      });
      queryClient.setQueryData(['safety', 'killSwitch'], updated);
      announcePolite('Kill switch re-armed to ARMED.');
      pushToast({ tone: 'success', title: 'Trading re-armed (DEMO)' });
      onOpenChange(false);
    } catch (err) {
      setPhrase('');
      setErrorMsg(err instanceof Error ? err.message : 'Re-arm rejected by server');
      setGate(1);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/75" />
        <Dialog.Content className="fixed top-1/2 left-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-md border border-hairline bg-surface-1 p-6 shadow-2xl">
          <div className="flex items-center gap-2 text-fg-primary">
            <Lock className="h-5 w-5 text-gov-warning" aria-hidden="true" />
            <Dialog.Title className="text-base font-semibold">
              Two-Gate Kill Switch Re-Arm ({gate === 1 ? 'Gate 1: Pre-Flight' : 'Gate 2: Attestation'})
            </Dialog.Title>
          </div>
          <Dialog.Description className="mt-1.5 text-xs text-fg-secondary">
            {gate === 1
              ? 'Verify all server pre-flight checks pass before unlocking operator attestation.'
              : 'Record a resolution note, exact attestation phrase, and step-up password to re-arm demo trading.'}
          </Dialog.Description>

          {errorMsg && (
            <div
              role="alert"
              className="mt-3 rounded border border-gov-negative/55 bg-gov-negative/12 p-2.5 text-xs text-gov-negative"
            >
              {errorMsg}
            </div>
          )}

          {gate === 1 ? (
            <div className="mt-4 space-y-3">
              <p className="text-xs text-fg-secondary">
                All 7 server-evaluated pre-flight checks must pass before proceeding. The OS sentinel{' '}
                <code>C:\ProgramData\ai_forex\KILL_SWITCH.LOCK</code> must be cleared by an
                administrator on the host; the UI cannot remove it.
              </p>

              {preflight.isLoading && (
                <div className="h-28 animate-pulse rounded bg-surface-2" aria-busy="true" />
              )}
              {preflight.error && (
                <div className="rounded border border-hairline bg-canvas p-3 text-xs text-fg-secondary">
                  Pre-flight endpoint not yet implemented or unreachable. Cannot verify system
                  safety — Re-arm remains blocked (fail-closed).
                </div>
              )}
              {preflight.data && (
                <ul className="space-y-1.5 rounded border border-hairline bg-canvas p-3 text-xs">
                  {preflight.data.checks.map((c) => (
                    <li key={c.id} className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 text-fg-primary">
                        {c.passed ? (
                          <CheckCircle2 className="h-3.5 w-3.5 text-gov-positive" aria-hidden="true" />
                        ) : (
                          <XCircle className="h-3.5 w-3.5 text-gov-negative" aria-hidden="true" />
                        )}
                        {c.id}
                      </span>
                      <span className="text-fg-secondary">{c.detail}</span>
                    </li>
                  ))}
                </ul>
              )}

              <div className="mt-4 flex justify-end gap-3">
                <Dialog.Close asChild>
                  <button
                    type="button"
                    className="rounded border border-hairline bg-surface-2 px-4 py-2 text-sm text-fg-primary hover:bg-hairline"
                  >
                    Cancel
                  </button>
                </Dialog.Close>
                <button
                  type="button"
                  disabled={!preflight.data?.all_passed}
                  onClick={() => setGate(2)}
                  className="rounded bg-accent-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-accent-primary-hover disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Continue to Gate 2
                </button>
              </div>
            </div>
          ) : (
            <form
              onSubmit={(e) => e.preventDefault()}
              className="mt-4 space-y-3"
            >
              <label className="block text-xs font-medium text-fg-secondary">
                Resolution note (required, min 20 characters)
                <textarea
                  rows={2}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="mt-1 w-full rounded border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted"
                  placeholder="Describe root cause and verification..."
                />
              </label>

              <label className="block text-xs font-medium text-fg-secondary">
                Type exact attestation phrase: <code>{REQUIRED_PHRASE}</code>
                <input
                  type="text"
                  value={phrase}
                  onChange={(e) => setPhrase(e.target.value)}
                  className="mt-1 w-full rounded border border-hairline bg-canvas px-3 py-2 font-mono-num text-sm text-fg-primary"
                />
              </label>

              <label className="block text-xs font-medium text-fg-secondary">
                Operator password (single-use step-up re-auth)
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  className="mt-1 w-full rounded border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary"
                />
              </label>

              <div className="mt-4 flex justify-between">
                <button
                  type="button"
                  onClick={() => setGate(1)}
                  className="rounded border border-hairline bg-surface-2 px-3 py-2 text-xs text-fg-primary hover:bg-hairline"
                >
                  Back to Gate 1
                </button>
                <div className="flex gap-2">
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      className="rounded border border-hairline bg-surface-2 px-4 py-2 text-sm text-fg-primary hover:bg-hairline"
                    >
                      Cancel
                    </button>
                  </Dialog.Close>
                  <button
                    type="button"
                    disabled={!canSubmitGate2}
                    onClick={() => void handleRearm()}
                    className="inline-flex items-center gap-1.5 rounded bg-gov-positive px-4 py-2 text-sm font-semibold text-on-positive disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                    {submitting ? 'Re-arming...' : 'Confirm Re-Arm'}
                  </button>
                </div>
              </div>
            </form>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
