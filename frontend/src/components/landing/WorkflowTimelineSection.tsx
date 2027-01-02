import { WORKFLOW_TIMELINE } from '@/data/landingContent';

export function WorkflowTimelineSection() {
  return (
    <section className="border-b border-hairline bg-surface-1/35 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-accent-sky">
            Operator Flow
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-fg-primary sm:text-3xl">
            From OTP verification to audited execution
          </h2>
        </div>

        <ol className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
          {WORKFLOW_TIMELINE.map((item) => (
            <li
              key={item.step}
              className="rounded-lg border border-hairline bg-canvas p-5"
            >
              <span className="font-mono-num text-xs font-bold text-accent-sky">
                STEP {item.step}
              </span>
              <h3 className="mt-2 text-sm font-bold text-fg-primary">{item.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-fg-secondary">{item.detail}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
