import { AlertCircle, Clock, Database } from 'lucide-react';
import { BackendNotImplementedError, HttpApiError } from '@/lib/api';

interface QueryPanelStateProps {
  isLoading: boolean;
  error: unknown;
  onRetry?: () => void;
  title: string;
}

export function QueryPanelState({ isLoading, error, onRetry, title }: QueryPanelStateProps) {
  if (isLoading) {
    return (
      <div
        aria-busy="true"
        className="rounded-md border border-hairline bg-surface-1 p-4"
      >
        <div className="mb-2 h-4 w-40 animate-pulse rounded bg-surface-2" />
        <div className="h-12 w-full animate-pulse rounded bg-surface-2" />
      </div>
    );
  }

  if (error instanceof BackendNotImplementedError) {
    return (
      <div className="rounded-md border border-hairline bg-surface-1 p-4 text-sm">
        <div className="flex items-center gap-2 font-medium text-fg-secondary">
          <Database className="h-4 w-4 text-accent-sky" aria-hidden="true" />
          <span>{title} — Backend endpoint not yet implemented</span>
        </div>
        <p className="mt-1 text-xs text-fg-muted">
          Awaiting FastAPI {error.producerPhase} delivery. No simulated or placeholder figures are
          displayed.
        </p>
      </div>
    );
  }

  if (error) {
    const reqId = error instanceof HttpApiError ? error.requestId : 'n/a';
    const code = error instanceof HttpApiError ? error.code : 'ERROR';
    const msg = error instanceof Error ? error.message : 'Unexpected error';
    return (
      <div
        role="alert"
        className="rounded-md border border-gov-negative/45 bg-gov-negative/12 p-4 text-sm"
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium text-gov-negative">
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            <span>
              {title}: {code}
            </span>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="rounded border border-hairline bg-surface-2 px-2.5 py-1 text-xs text-fg-primary hover:border-accent-sky/50 hover:bg-hairline"
            >
              Retry
            </button>
          )}
        </div>
        <p className="mt-1 text-xs text-fg-primary">{msg}</p>
        <p className="mt-1 font-mono-num text-[11px] text-fg-secondary">request_id: {reqId}</p>
      </div>
    );
  }

  return null;
}

export function EmptyStateCard({ message, detail }: { message: string; detail?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-hairline bg-surface-1 px-4 py-8 text-center">
      <Clock className="mb-2 h-5 w-5 text-fg-muted" aria-hidden="true" />
      <p className="text-sm font-medium text-fg-primary">{message}</p>
      {detail && <p className="mt-1 text-xs text-fg-secondary">{detail}</p>}
    </div>
  );
}
