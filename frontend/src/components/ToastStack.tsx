import { useEffect } from 'react';
import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from 'lucide-react';
import { useAppStore, type ToastMessage } from '@/stores/appStore';

const TONE_META: Record<
  ToastMessage['tone'],
  { cls: string; icon: typeof Info; role: 'alert' | 'status' }
> = {
  info: {
    cls: 'border-accent-sky/45 bg-surface-1 text-fg-primary',
    icon: Info,
    role: 'status',
  },
  success: {
    cls: 'border-gov-positive/45 bg-surface-1 text-fg-primary',
    icon: CheckCircle2,
    role: 'status',
  },
  warning: {
    cls: 'border-gov-warning/55 bg-surface-1 text-fg-primary',
    icon: TriangleAlert,
    role: 'alert',
  },
  error: {
    cls: 'border-gov-negative/60 bg-surface-1 text-fg-primary',
    icon: AlertCircle,
    role: 'alert',
  },
};

const ICON_COLOR: Record<ToastMessage['tone'], string> = {
  info: 'text-accent-sky',
  success: 'text-gov-positive',
  warning: 'text-gov-warning',
  error: 'text-gov-negative',
};

function ToastItem({ toast, onDismiss }: { toast: ToastMessage; onDismiss: (id: string) => void }) {
  useEffect(() => {
    if (toast.tone === 'warning' || toast.tone === 'error') return;
    const timer = window.setTimeout(() => onDismiss(toast.id), 4500);
    return () => window.clearTimeout(timer);
  }, [toast.id, toast.tone, onDismiss]);

  const meta = TONE_META[toast.tone];
  const Icon = meta.icon;

  return (
    <div
      role={meta.role}
      aria-live={meta.role === 'alert' ? 'assertive' : 'polite'}
      className={`pointer-events-auto flex items-start gap-2.5 rounded-md border p-3 text-xs shadow-2xl ${meta.cls}`}
    >
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${ICON_COLOR[toast.tone]}`} aria-hidden="true" />
      <div className="min-w-0 flex-1 space-y-0.5">
        <p className="font-semibold text-fg-primary">{toast.title}</p>
        {toast.detail && <p className="break-words text-fg-secondary">{toast.detail}</p>}
      </div>
      <button
        type="button"
        onClick={() => onDismiss(toast.id)}
        aria-label="Dismiss notification"
        className="shrink-0 rounded p-0.5 text-fg-muted hover:bg-surface-2 hover:text-fg-primary"
      >
        <X className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
    </div>
  );
}

export function ToastStack() {
  const toasts = useAppStore((s) => s.toasts);
  const dismissToast = useAppStore((s) => s.dismissToast);

  if (toasts.length === 0) return null;

  return (
    <div
      aria-label="Notifications"
      className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-[calc(100%-2rem)] max-w-sm flex-col gap-2"
    >
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={dismissToast} />
      ))}
    </div>
  );
}
