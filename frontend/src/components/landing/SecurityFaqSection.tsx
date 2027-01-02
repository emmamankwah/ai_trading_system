import { ChevronDown } from 'lucide-react';
import { SECURITY_FAQS } from '@/data/landingContent';

export function SecurityFaqSection() {
  return (
    <section id="faq" className="border-b border-hairline py-16 sm:py-20">
      <div className="mx-auto max-w-4xl px-4 sm:px-6">
        <div className="space-y-2 text-center">
          <p className="text-xs font-bold uppercase tracking-wider text-accent-sky">
            Security &amp; Governance
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-10 space-y-4">
          {SECURITY_FAQS.map((item) => (
            <details
              key={item.question}
              className="group rounded-lg border border-hairline bg-surface-1 px-5 py-4"
            >
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-fg-primary">
                <span>{item.question}</span>
                <ChevronDown
                  className="h-4 w-4 shrink-0 text-fg-secondary transition-transform duration-200 group-open:rotate-180"
                  aria-hidden="true"
                />
              </summary>
              <p className="mt-3 text-xs leading-relaxed text-fg-secondary">{item.answer}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
