import { ShieldCheck } from 'lucide-react';
import { SAFETY_PILLARS } from '@/data/landingContent';

export function SafetyPillarsSection() {
  return (
    <section id="safety" className="border-b border-hairline bg-surface-1/35 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-accent-sky">Safety First</p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            Engineered to fail closed at every layer
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            Core trading invariants are enforced deterministically on the server rather than
            delegated to LLM prompts or browser state.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
          {SAFETY_PILLARS.map((pillar) => (
            <article
              key={pillar.title}
              className="flex flex-col justify-between rounded-lg border border-hairline bg-surface-1 p-5 transition-colors hover:border-accent-sky/50"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <ShieldCheck className="h-5 w-5 text-gov-positive" aria-hidden="true" />
                  <span className="rounded border border-hairline bg-surface-2 px-2 py-0.5 text-[11px] font-bold tracking-wide text-fg-secondary">
                    {pillar.badge}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-fg-primary">{pillar.title}</h3>
                <p className="text-xs leading-relaxed text-fg-secondary">{pillar.description}</p>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
