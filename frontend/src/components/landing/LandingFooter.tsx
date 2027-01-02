import { Link } from 'react-router-dom';
import { BrandMark } from '@/components/auth/BrandMark';

export function LandingFooter() {
  return (
    <footer className="border-t border-hairline bg-surface-1">
      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between">
        <div className="space-y-2">
          <BrandMark compact />
          <p className="max-w-md text-xs text-fg-muted">
            DEMO DATA — NOT REAL MONEY. Built strictly for autonomous Forex research, deterministic
            risk validation, and verified MetaTrader 5 demo execution.
          </p>
        </div>

        <nav aria-label="Footer links" className="flex flex-wrap items-center gap-5 text-xs text-fg-secondary">
          <Link to="/overview" className="hover:text-fg-primary">
            Overview
          </Link>
          <Link to="/markets" className="hover:text-fg-primary">
            Markets
          </Link>
          <Link to="/risk" className="hover:text-fg-primary">
            Risk Console
          </Link>
          <Link to="/login" className="hover:text-fg-primary">
            Sign In
          </Link>
          <Link to="/signup" className="hover:text-fg-primary">
            Sign Up
          </Link>
          <Link to="/forgot-password" className="hover:text-fg-primary">
            Reset Password
          </Link>
        </nav>
      </div>
    </footer>
  );
}
