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
          <li key={label} className="flex flex-1 items-center gap-2">
            <span
              className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-bold ${
                done
                  ? 'border-[#3FB950] bg-[#3FB950]/15 text-[#3FB950]'
                  : active
                    ? 'border-[#58A6FF] bg-[#58A6FF]/15 text-[#58A6FF]'
                    : 'border-[#2A3444] bg-[#0B0F14] text-[#7D8A99]'
              }`}
              aria-current={active ? 'step' : undefined}
            >
              {done ? <Check className="h-3 w-3" aria-hidden="true" /> : idx + 1}
            </span>
            <span
              className={`truncate text-[11px] font-medium ${
                active ? 'text-[#E6EDF3]' : done ? 'text-[#9AA7B4]' : 'text-[#7D8A99]'
              }`}
            >
              {label}
            </span>
            {idx < steps.length - 1 && (
              <span
                className={`hidden h-px flex-1 sm:block ${done ? 'bg-[#3FB950]/60' : 'bg-[#2A3444]'}`}
                aria-hidden="true"
              />
            )}
          </li>
        );
      })}
    </ol>
  );
}
