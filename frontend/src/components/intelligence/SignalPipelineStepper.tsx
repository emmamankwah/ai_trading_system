const STAGES = [
  '1. Candle',
  '2. TA + ML + FA',
  '3. Proposal',
  '4. Independent Eval',
  '5. Risk Gates 0–9',
  '6. Ed25519 Order',
];

export function SignalPipelineStepper({ activeStage = 0 }: { activeStage?: number }) {
  return (
    <ol className="flex flex-wrap gap-2 text-[11px]" aria-label="Decision pipeline stages">
      {STAGES.map((label, idx) => {
        const done = idx < activeStage;
        const active = idx === activeStage;
        return (
          <li
            key={label}
            className={`rounded border px-2 py-1 font-medium ${
              done
                ? 'border-[#2EA043]/40 bg-[#2EA043]/15 text-[#56D364]'
                : active
                  ? 'border-[#58A6FF]/50 bg-[#58A6FF]/15 text-[#58A6FF]'
                  : 'border-[#2A3444] bg-[#0B0F14] text-[#9AA7B4]'
            }`}
          >
            {label}
          </li>
        );
      })}
    </ol>
  );
}
