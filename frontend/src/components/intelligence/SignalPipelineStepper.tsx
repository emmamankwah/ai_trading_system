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
                ? 'border-gov-positive/45 bg-gov-positive/12 text-gov-positive'
                : active
                  ? 'border-accent-sky/50 bg-accent-sky/12 text-accent-sky'
                  : 'border-hairline bg-canvas text-fg-secondary'
            }`}
          >
            {label}
          </li>
        );
      })}
    </ol>
  );
}
