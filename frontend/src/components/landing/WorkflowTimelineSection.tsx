import { WORKFLOW_TIMELINE } from '@/data/landingContent';

export function WorkflowTimelineSection() {
  return (
    <section className="border-b border-[#2A3444] bg-[#121821]/40 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-[#58A6FF]">
            Operator Flow
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3] sm:text-3xl">
            From OTP verification to audited execution
          </h2>
        </div>

        <ol className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
          {WORKFLOW_TIMELINE.map((item) => (
            <li
              key={item.step}
              className="rounded-lg border border-[#2A3444] bg-[#0B0F14] p-5"
            >
              <span className="font-mono-num text-xs font-bold text-[#58A6FF]">
                STEP {item.step}
              </span>
              <h3 className="mt-2 text-sm font-bold text-[#E6EDF3]">{item.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#9AA7B4]">{item.detail}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
