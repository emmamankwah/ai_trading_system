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
        className="rounded-md border border-[#2A3444] bg-[#121821] p-4"
      >
        <div className="mb-2 h-4 w-40 animate-pulse rounded bg-[#1A2230]" />
        <div className="h-12 w-full animate-pulse rounded bg-[#1A2230]" />
      </div>
    );
  }

  if (error instanceof BackendNotImplementedError) {
    return (
      <div className="rounded-md border border-[#2A3444] bg-[#121821] p-4 text-sm">
        <div className="flex items-center gap-2 font-medium text-[#9AA7B4]">
          <Database className="h-4 w-4 text-[#58A6FF]" aria-hidden="true" />
          <span>{title} — Backend endpoint not yet implemented</span>
        </div>
        <p className="mt-1 text-xs text-[#7D8A99]">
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
        className="rounded-md border border-[#F85149]/40 bg-[#F85149]/10 p-4 text-sm"
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium text-[#F85149]">
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            <span>
              {title}: {code}
            </span>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="rounded border border-[#2A3444] bg-[#1A2230] px-2.5 py-1 text-xs text-[#E6EDF3] hover:bg-[#2A3444]"
            >
              Retry
            </button>
          )}
        </div>
        <p className="mt-1 text-xs text-[#E6EDF3]">{msg}</p>
        <p className="mt-1 font-mono-num text-[11px] text-[#9AA7B4]">request_id: {reqId}</p>
      </div>
    );
  }

  return null;
}

export function EmptyStateCard({ message, detail }: { message: string; detail?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-[#2A3444] bg-[#121821] px-4 py-8 text-center">
      <Clock className="mb-2 h-5 w-5 text-[#7D8A99]" aria-hidden="true" />
      <p className="text-sm font-medium text-[#E6EDF3]">{message}</p>
      {detail && <p className="mt-1 text-xs text-[#9AA7B4]">{detail}</p>}
    </div>
  );
}
