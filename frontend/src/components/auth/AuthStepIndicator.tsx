import { Check } from 'lucide-react';

interface AuthStepIndicatorProps {
  steps: string[];
  currentStep: number;
}

export function AuthStepIndicator({ steps, currentStep }: AuthStepIndicatorProps) {
  return (
    <ol className="flex items-center gap-2" aria-label="Progress steps">
      {steps.map((label, idx) => {
        const done = idx < currentStep;
        const active = idx === currentStep;
        return (
          <li
            key={label}
            aria-current={active ? 'step' : undefined}
            className="flex flex-1 items-center gap-2"
          >
            <span
              className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-bold ${
                done
                  ? 'border-gov-positive bg-gov-positive/15 text-gov-positive'
                  : active
                    ? 'border-accent-sky bg-accent-sky/15 text-accent-sky'
                    : 'border-hairline bg-canvas text-fg-muted'
              }`}
            >
              {done ? <Check className="h-3 w-3" aria-hidden="true" /> : idx + 1}
            </span>
            <span
              className={`truncate text-[11px] font-medium ${
                active ? 'text-fg-primary' : done ? 'text-fg-secondary' : 'text-fg-muted'
              }`}
            >
              {label}
              {done && <span className="sr-only"> (completed)</span>}
            </span>
            {idx < steps.length - 1 && (
              <span
                className={`hidden h-px flex-1 sm:block ${done ? 'bg-gov-positive/60' : 'bg-hairline'}`}
                aria-hidden="true"
              />
            )}
          </li>
        );
      })}
    </ol>
  );
}
