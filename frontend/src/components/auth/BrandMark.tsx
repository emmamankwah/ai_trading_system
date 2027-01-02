import { Activity } from 'lucide-react';

interface BrandMarkProps {
  compact?: boolean;
}

export function BrandMark({ compact = false }: BrandMarkProps) {
  return (
    <div className="inline-flex items-center gap-2.5">
      <span className="flex h-8 w-8 items-center justify-center rounded-md border border-accent-sky/45 bg-accent-sky/12 text-accent-sky">
        <Activity className="h-4 w-4" aria-hidden="true" />
      </span>
      <div className="flex flex-col leading-tight">
        <span className="text-sm font-bold tracking-tight text-fg-primary">
          AI Forex <span className="text-accent-sky">Terminal</span>
        </span>
        {!compact && (
          <span className="text-[11px] font-medium uppercase tracking-wider text-fg-muted">
            Deterministic Demo Platform
          </span>
        )}
      </div>
    </div>
  );
}
