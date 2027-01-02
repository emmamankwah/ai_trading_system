import { Check, Circle } from 'lucide-react';
import { evaluatePasswordStrength } from '@/lib/authValidation';

interface PasswordStrengthMeterProps {
  password: string;
}

const BAR_COLORS: Record<number, string> = {
  0: 'bg-hairline',
  1: 'bg-gov-negative',
  2: 'bg-gov-negative',
  3: 'bg-gov-warning',
  4: 'bg-accent-sky',
  5: 'bg-gov-positive',
};

export function PasswordStrengthMeter({ password }: PasswordStrengthMeterProps) {
  const { score, label, rules } = evaluatePasswordStrength(password);

  return (
    <div className="space-y-2 rounded-md border border-hairline bg-canvas/70 p-3">
      <div className="flex items-center justify-between text-[11px]">
        <span className="font-medium text-fg-secondary">Password strength</span>
        <span
          className={`font-semibold ${
            score >= 5
              ? 'text-gov-positive'
              : score === 4
                ? 'text-accent-sky'
                : score === 3
                  ? 'text-gov-warning'
                  : score > 0
                    ? 'text-gov-negative'
                    : 'text-fg-muted'
          }`}
        >
          {label}
        </span>
      </div>

      <div className="grid grid-cols-5 gap-1" aria-hidden="true">
        {[1, 2, 3, 4, 5].map((segment) => (
          <span
            key={segment}
            className={`h-1.5 rounded-full transition-colors ${
              segment <= score ? BAR_COLORS[score] : 'bg-hairline'
            }`}
          />
        ))}
      </div>

      <ul className="grid grid-cols-1 gap-1 pt-0.5 text-[11px] sm:grid-cols-2">
        {rules.map((rule) => (
          <li
            key={rule.id}
            className={`flex items-center gap-1.5 ${rule.passed ? 'text-gov-positive' : 'text-fg-muted'}`}
          >
            {rule.passed ? (
              <Check className="h-3 w-3 shrink-0" aria-hidden="true" />
            ) : (
              <Circle className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
            )}
            <span>{rule.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
