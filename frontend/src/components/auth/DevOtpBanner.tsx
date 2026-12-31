import { Terminal } from 'lucide-react';

interface DevOtpBannerProps {
  code: string;
  onFillCode?: (code: string) => void;
}

export function DevOtpBanner({ code, onFillCode }: DevOtpBannerProps) {
  return (
    <div
      role="status"
      className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#58A6FF]/40 bg-[#58A6FF]/10 px-3 py-2.5 text-xs text-[#E6EDF3]"
    >
      <div className="flex items-center gap-2">
        <Terminal className="h-4 w-4 shrink-0 text-[#58A6FF]" aria-hidden="true" />
        <span>
          Local dev preview code:{' '}
          <strong className="font-mono-num tracking-widest text-[#58A6FF]">{code}</strong>
        </span>
      </div>
      {onFillCode && (
        <button
          type="button"
          onClick={() => onFillCode(code)}
          className="rounded border border-[#58A6FF]/50 bg-[#0B0F14] px-2 py-0.5 text-[11px] font-semibold text-[#58A6FF] transition-colors hover:bg-[#58A6FF]/20"
        >
          Auto-fill
        </button>
      )}
    </div>
  );
}
