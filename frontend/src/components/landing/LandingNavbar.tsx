import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight } from 'lucide-react';
import { BrandMark } from '@/components/auth/BrandMark';

const NAV_LINKS = [
  { href: '#safety', label: 'Safety' },
  { href: '#architecture', label: 'Architecture' },
  { href: '#demoguard', label: 'DemoGuard' },
  { href: '#workspace', label: 'Workspace' },
  { href: '#faq', label: 'FAQ' },
];

export function LandingNavbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-[#2A3444] bg-[#0B0F14]/92 backdrop-blur">
      <div className="flex h-8 items-center justify-between border-b border-[#2A3444] bg-[#1A2230] px-4 text-[11px]">
        <span className="inline-flex items-center gap-1.5 font-extrabold tracking-wide text-[#F2C94C]">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span className="rounded bg-[#F2C94C] px-1.5 py-0.5 text-[#1A1300]">
            DEMO MODE ONLY — NO REAL MONEY
          </span>
        </span>
        <span className="hidden font-mono-num text-[#9AA7B4] sm:inline">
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
              className="text-xs font-medium text-[#9AA7B4] transition-colors hover:text-[#E6EDF3]"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <Link
            to="/login"
            className="rounded-md border border-[#2A3444] bg-[#121821] px-3 py-1.5 text-xs font-semibold text-[#E6EDF3] transition-colors hover:border-[#58A6FF]/60"
          >
            Sign In
          </Link>
          <Link
            to="/signup"
            className="inline-flex items-center gap-1 rounded-md bg-[#58A6FF] px-3 py-1.5 text-xs font-semibold text-[#0B0F14] transition-colors hover:bg-[#79B8FF]"
          >
            Create Account
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </header>
  );
}
