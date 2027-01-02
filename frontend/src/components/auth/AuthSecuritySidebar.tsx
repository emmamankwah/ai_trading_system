import { CheckCircle2, Lock, ShieldAlert, ShieldCheck } from 'lucide-react';
import { BrandMark } from '@/components/auth/BrandMark';

const GUARANTEES = [
  {
    icon: ShieldCheck,
    title: '6-Point DemoGuard Enforcement',
    detail: 'Verifies demo server allowlist, login allowlist, trade mode, and margin mode.',
  },
  {
    icon: Lock,
    title: 'HttpOnly Cookie + In-Memory CSRF',
    detail: 'Session tokens stay out of localStorage; mutations require X-CSRF-Token.',
  },
  {
    icon: ShieldAlert,
    title: 'Least-Privilege RBAC Default',
    detail: 'Self-registered accounts receive read-only viewer access after OTP verification.',
  },
];

export function AuthSecuritySidebar() {
  return (
    <aside className="hidden flex-col justify-between rounded-xl border border-hairline bg-surface-1/85 p-8 lg:flex">
      <div className="space-y-6">
        <BrandMark />
        <div className="space-y-2">
          <p className="inline-flex items-center gap-1.5 rounded border border-gov-positive/45 bg-gov-positive/12 px-2 py-0.5 text-[11px] font-semibold text-gov-positive">
            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
            live_trading_enabled = false
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary">
            Institutional safety architecture for autonomous FX research.
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            Every control-plane route operates in strict demo mode with deterministic risk gates,
            fail-closed kill switch controls, and SHA-256 hash-chained audit logging.
          </p>
        </div>

        <ul className="space-y-4 pt-2">
          {GUARANTEES.map(({ icon: Icon, title, detail }) => (
            <li key={title} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-hairline bg-surface-2 text-accent-sky">
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
              <div className="space-y-0.5">
                <p className="text-sm font-semibold text-fg-primary">{title}</p>
                <p className="text-xs leading-relaxed text-fg-secondary">{detail}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-8 border-t border-hairline pt-4 text-xs text-fg-muted">
        Broker credentials are never exposed to the browser or AI agents.
      </div>
    </aside>
  );
}
