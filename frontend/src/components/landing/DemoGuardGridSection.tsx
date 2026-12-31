import { CheckCircle2 } from 'lucide-react';
import { DEMOGUARD_CHECKS } from '@/data/landingContent';

export function DemoGuardGridSection() {
  return (
    <section id="demoguard" className="border-b border-[#2A3444] bg-[#121821]/40 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-[#3FB950]">
            Broker Isolation
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3] sm:text-3xl">
            Six-point DemoGuard verification
          </h2>
          <p className="text-sm leading-relaxed text-[#9AA7B4]">
            Before MT5 demo execution is ever marked verified, the isolated gateway validates all
            six safety predicates against live broker metadata.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {DEMOGUARD_CHECKS.map((check) => (
            <div
              key={check.id}
              className="flex items-start gap-3 rounded-lg border border-[#2A3444] bg-[#0B0F14] p-4"
            >
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#3FB950]" aria-hidden="true" />
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono-num text-[11px] font-bold text-[#58A6FF]">
                    {check.id}
                  </span>
                  <h3 className="text-sm font-semibold text-[#E6EDF3]">{check.label}</h3>
                </div>
                <p className="text-xs leading-relaxed text-[#9AA7B4]">{check.requirement}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
