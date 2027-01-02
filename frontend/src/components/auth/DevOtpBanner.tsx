import { Terminal } from 'lucide-react';

interface DevOtpBannerProps {
  code: string;
  onFillCode?: (code: string) => void;
}

export function DevOtpBanner({ code, onFillCode }: DevOtpBannerProps) {
  return (
    <div
      role="status"
      className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-accent-sky/40 bg-accent-sky/10 px-3 py-2.5 text-xs text-fg-primary"
    >
      <div className="flex items-center gap-2">
        <Terminal className="h-4 w-4 shrink-0 text-accent-sky" aria-hidden="true" />
        <span>
          Local dev preview code:{' '}
          <strong className="font-mono-num tracking-widest text-accent-sky">{code}</strong>
        </span>
      </div>
      {onFillCode && (
        <button
          type="button"
          onClick={() => onFillCode(code)}
          className="rounded border border-accent-sky/50 bg-canvas px-2 py-0.5 text-[11px] font-semibold text-accent-sky transition-colors hover:bg-accent-sky/20"
        >
          Auto-fill
        </button>
      )}
    </div>
  );
}
