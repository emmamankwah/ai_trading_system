import { Link } from 'react-router-dom';
import { AlertTriangle, ShieldCheck } from 'lucide-react';

interface DemoSafetyStripProps {
  rightLabel?: string;
  showHomeLink?: boolean;
}

export function DemoSafetyStrip({
  rightLabel = '127.0.0.1 Local Control Plane',
  showHomeLink = true,
}: DemoSafetyStripProps) {
  return (
    <header className="sticky top-0 z-40 flex h-12 w-full items-center justify-between gap-3 border-b border-[#2A3444] bg-[#1A2230]/95 px-4 backdrop-blur">
      <div className="flex items-center gap-3">
        <span className="inline-flex items-center gap-1.5 rounded bg-[#F2C94C] px-2.5 py-1 text-xs font-extrabold tracking-wide text-[#1A1300]">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          DEMO MODE ONLY — NO REAL MONEY
        </span>
        {showHomeLink && (
          <Link
            to="/"
            className="hidden text-xs font-medium text-[#9AA7B4] transition-colors hover:text-[#E6EDF3] sm:inline"
          >
            Platform Home
          </Link>
        )}
      </div>

      <div className="flex items-center gap-2 text-xs text-[#9AA7B4]">
        <ShieldCheck className="h-3.5 w-3.5 text-[#3FB950]" aria-hidden="true" />
        <span className="hidden sm:inline">{rightLabel}</span>
      </div>
    </header>
  );
}
