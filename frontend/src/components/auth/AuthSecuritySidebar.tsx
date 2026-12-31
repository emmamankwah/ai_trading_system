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
    <aside className="hidden flex-col justify-between rounded-xl border border-[#2A3444] bg-[#121821]/85 p-8 lg:flex">
      <div className="space-y-6">
        <BrandMark />
        <div className="space-y-2">
          <p className="inline-flex items-center gap-1.5 rounded border border-[#3FB950]/40 bg-[#3FB950]/10 px-2 py-0.5 text-[11px] font-semibold text-[#3FB950]">
            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
            live_trading_enabled = false
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3]">
            Institutional safety architecture for autonomous FX research.
          </h2>
          <p className="text-sm leading-relaxed text-[#9AA7B4]">
            Every control-plane route operates in strict demo mode with deterministic risk gates,
            fail-closed kill switch controls, and SHA-256 hash-chained audit logging.
          </p>
        </div>

        <ul className="space-y-4 pt-2">
          {GUARANTEES.map(({ icon: Icon, title, detail }) => (
            <li key={title} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[#2A3444] bg-[#1A2230] text-[#58A6FF]">
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
              <div className="space-y-0.5">
                <p className="text-sm font-semibold text-[#E6EDF3]">{title}</p>
                <p className="text-xs leading-relaxed text-[#9AA7B4]">{detail}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-8 border-t border-[#2A3444] pt-4 text-xs text-[#7D8A99]">
        Broker credentials are never exposed to the browser or AI agents.
      </div>
    </aside>
  );
}
