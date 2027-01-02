import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight } from 'lucide-react';
import { BrandMark } from '@/components/auth/BrandMark';
import { ThemeSwitcher } from '@/components/ThemeSwitcher';

const NAV_LINKS = [
  { href: '#workspace', label: 'Workspace' },
  { href: '#safety', label: 'Safety' },
  { href: '#demoguard', label: 'DemoGuard' },
  { href: '#architecture', label: 'Architecture' },
  { href: '#faq', label: 'FAQ' },
];

export function LandingNavbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-hairline bg-canvas/92 backdrop-blur">
      <div className="flex h-8 items-center justify-between border-b border-hairline bg-surface-2 px-4 text-[11px]">
        <span className="inline-flex items-center gap-1.5 font-bold tracking-wide text-gov-warning">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span className="rounded border border-gov-warning/55 bg-gov-warning/12 px-1.5 py-0.5 whitespace-nowrap text-gov-warning">
            DEMO MODE ONLY — NO REAL MONEY
          </span>
        </span>
        <span className="hidden font-mono-num text-fg-secondary sm:inline">
          live_trading_enabled: false
        </span>
      </div>

      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link to="/" className="shrink-0">
          <BrandMark compact />
        </Link>

        <nav aria-label="Landing navigation" className="hidden items-center gap-6 md:flex">
          {NAV_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <ThemeSwitcher />
          <Link
            to="/login"
            className="rounded-md border border-hairline bg-surface-1 px-3 py-1.5 text-xs font-semibold text-fg-primary transition-colors hover:border-accent-sky/60"
          >
            Sign In
          </Link>
          <Link
            to="/signup"
            className="inline-flex items-center gap-1 rounded-md bg-accent-primary px-3 py-1.5 text-xs font-semibold text-on-primary transition-colors hover:bg-accent-primary-hover"
          >
            Create Account
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </header>
  );
}
