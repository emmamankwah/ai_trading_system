import { SECURITY_FAQS } from '@/data/landingContent';

export function SecurityFaqSection() {
  return (
    <section id="faq" className="border-b border-[#2A3444] py-16 sm:py-20">
      <div className="mx-auto max-w-4xl px-4 sm:px-6">
        <div className="space-y-2 text-center">
          <p className="text-xs font-bold uppercase tracking-wider text-[#58A6FF]">
            Security &amp; Governance
          </p>
          <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3] sm:text-3xl">
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-10 space-y-4">
          {SECURITY_FAQS.map((item) => (
            <details
              key={item.question}
              className="group rounded-lg border border-[#2A3444] bg-[#121821] px-5 py-4"
            >
              <summary className="cursor-pointer list-none text-sm font-semibold text-[#E6EDF3]">
                {item.question}
              </summary>
              <p className="mt-3 text-xs leading-relaxed text-[#9AA7B4]">{item.answer}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
