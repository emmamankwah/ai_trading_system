import { Check } from 'lucide-react';
import { ARCHITECTURE_ZONES } from '@/data/landingContent';

export function ArchitectureZonesSection() {
  return (
    <section id="architecture" className="border-b border-hairline py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-accent-sky">
            Trust Boundaries
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            Four-zone isolated platform architecture
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            Strict import-linter and API contracts separate market ingestion, advisory AI agents,
            the deterministic risk engine, and the local MT5 demo gateway.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2">
          {ARCHITECTURE_ZONES.map((zone) => (
            <article
              key={zone.zone}
              className="rounded-lg border border-hairline bg-surface-1 p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono-num text-xs font-bold text-accent-sky">{zone.zone}</span>
                <span className="rounded border border-hairline bg-surface-2 px-2.5 py-0.5 text-[11px] font-medium text-fg-secondary">
                  {zone.boundary}
                </span>
              </div>
              <h3 className="mt-2 text-base font-bold text-fg-primary">{zone.title}</h3>
              <ul className="mt-4 space-y-2 text-xs text-fg-secondary">
                {zone.responsibilities.map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-gov-positive" aria-hidden="true" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
