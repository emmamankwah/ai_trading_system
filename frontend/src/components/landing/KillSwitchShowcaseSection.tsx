import { Lock, Pause, ShieldAlert, Square } from 'lucide-react';
import { KILL_SWITCH_STATES } from '@/data/landingContent';

const TONE_BADGE = {
  positive: 'border-gov-positive/45 bg-gov-positive/12 text-gov-positive',
  warning: 'border-gov-warning/55 bg-gov-warning/12 text-gov-warning',
  negative: 'border-gov-negative/55 bg-gov-negative/12 text-gov-negative',
  muted: 'border-fg-muted/45 bg-surface-2 text-fg-secondary',
};

const STATE_ICON = {
  ARMED: ShieldAlert,
  HALT_NEW_ENTRIES: Pause,
  EMERGENCY_FLATTEN: Square,
  LOCKED_OUT: Lock,
};

export function KillSwitchShowcaseSection() {
  return (
    <section className="border-b border-hairline py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-gov-negative">
            Emergency Control
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            Four-state fail-closed Kill Switch
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            The system boots into <span className="font-mono-num text-fg-primary">LOCKED_OUT</span>{' '}
            until an operator clears pre-flight checks, enters the confirmation phrase, and completes
            single-use step-up password re-authentication.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {KILL_SWITCH_STATES.map((item) => {
            const Icon = STATE_ICON[item.state];
            return (
              <article
                key={item.state}
                className="flex flex-col justify-between rounded-lg border border-hairline bg-surface-1 p-5"
              >
                <div className="space-y-3">
                  <span
                    className={`inline-flex items-center gap-1.5 rounded border px-2 py-1 text-[11px] font-bold ${TONE_BADGE[item.tone]}`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    {item.state}
                  </span>
                  <h3 className="text-sm font-bold text-fg-primary">{item.label}</h3>
                  <p className="text-xs leading-relaxed text-fg-secondary">{item.summary}</p>
                </div>
                <p className="mt-4 border-t border-hairline pt-3 text-[11px] text-fg-muted">
                  Step-up reauth required: {item.requiresStepUp ? 'Yes' : 'Operator CSRF'}
                </p>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
