import { Activity } from 'lucide-react';

interface BrandMarkProps {
  compact?: boolean;
}

export function BrandMark({ compact = false }: BrandMarkProps) {
  return (
    <div className="inline-flex items-center gap-2.5">
      <span className="flex h-8 w-8 items-center justify-center rounded-md border border-[#58A6FF]/40 bg-[#58A6FF]/10 text-[#58A6FF]">
        <Activity className="h-4 w-4" aria-hidden="true" />
      </span>
      <div className="flex flex-col leading-tight">
        <span className="text-sm font-bold tracking-tight text-[#E6EDF3]">
          AI Forex <span className="text-[#58A6FF]">Terminal</span>
        </span>
        {!compact && (
          <span className="text-[10px] font-medium uppercase tracking-wider text-[#7D8A99]">
            Deterministic Demo Platform
          </span>
        )}
      </div>
    </div>
  );
}
