import { AlertCircle, CheckCircle2, Info, TriangleAlert } from 'lucide-react';

export type AuthAlertTone = 'error' | 'success' | 'info' | 'warning';

interface AuthAlertProps {
  tone: AuthAlertTone;
  title?: string;
  message: string;
}

const TONE_STYLES: Record<AuthAlertTone, string> = {
  error: 'border-gov-negative/50 bg-gov-negative/12 text-gov-negative',
  success: 'border-gov-positive/50 bg-gov-positive/12 text-gov-positive',
  info: 'border-accent-sky/50 bg-accent-sky/12 text-accent-sky',
  warning: 'border-gov-warning/55 bg-gov-warning/12 text-gov-warning',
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
        {title && <p className="font-semibold text-fg-primary">{title}</p>}
        <p>{message}</p>
      </div>
    </div>
  );
}
