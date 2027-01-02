import { Link } from 'react-router-dom';
import { AlertTriangle, ShieldCheck } from 'lucide-react';
import { ThemeSwitcher } from '@/components/ThemeSwitcher';

interface DemoSafetyStripProps {
  rightLabel?: string;
  showHomeLink?: boolean;
}

export function DemoSafetyStrip({
  rightLabel = '127.0.0.1 Local Control Plane',
  showHomeLink = true,
}: DemoSafetyStripProps) {
  return (
    <header className="sticky top-0 z-40 flex h-12 w-full items-center justify-between gap-3 border-b border-hairline bg-surface-2/95 px-4 backdrop-blur">
      <div className="flex items-center gap-3">
        <span className="inline-flex shrink-0 items-center gap-1.5 rounded border border-gov-warning/55 bg-gov-warning/12 px-2.5 py-1 text-xs font-bold tracking-wide whitespace-nowrap text-gov-warning">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          DEMO MODE ONLY — NO REAL MONEY
        </span>
        {showHomeLink && (
          <Link
            to="/"
            className="hidden text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary sm:inline"
          >
            Platform Home
          </Link>
        )}
      </div>

      <div className="flex items-center gap-3 text-xs text-fg-secondary">
        <div className="hidden items-center gap-1.5 sm:flex">
          <ShieldCheck className="h-3.5 w-3.5 text-gov-positive" aria-hidden="true" />
          <span>{rightLabel}</span>
        </div>
        <ThemeSwitcher />
      </div>
    </header>
  );
}
