import { AlertCircle, CheckCircle2, Info, TriangleAlert } from 'lucide-react';

export type AuthAlertTone = 'error' | 'success' | 'info' | 'warning';

interface AuthAlertProps {
  tone: AuthAlertTone;
  title?: string;
  message: string;
}

const TONE_STYLES: Record<AuthAlertTone, string> = {
  error: 'border-[#F85149]/50 bg-[#F85149]/10 text-[#F85149]',
  success: 'border-[#3FB950]/50 bg-[#3FB950]/10 text-[#3FB950]',
  info: 'border-[#58A6FF]/50 bg-[#58A6FF]/10 text-[#58A6FF]',
  warning: 'border-[#D29922]/50 bg-[#D29922]/10 text-[#D29922]',
};

const TONE_ICON = {
  error: AlertCircle,
  success: CheckCircle2,
  info: Info,
  warning: TriangleAlert,
};

export function AuthAlert({ tone, title, message }: AuthAlertProps) {
  const Icon = TONE_ICON[tone];
  const role = tone === 'error' || tone === 'warning' ? 'alert' : 'status';

  return (
    <div
      role={role}
      aria-live={tone === 'error' ? 'assertive' : 'polite'}
      className={`flex items-start gap-2.5 rounded-md border p-3 text-xs leading-relaxed ${TONE_STYLES[tone]}`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="space-y-0.5">
        {title && <p className="font-semibold text-[#E6EDF3]">{title}</p>}
        <p>{message}</p>
      </div>
    </div>
  );
}
