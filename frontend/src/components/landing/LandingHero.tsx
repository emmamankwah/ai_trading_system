import { Link } from 'react-router-dom';
import { ArrowRight, ShieldCheck, Terminal } from 'lucide-react';
import { HeroTerminalPreview } from '@/components/landing/HeroTerminalPreview';

export function LandingHero() {
  return (
    <section className="relative overflow-hidden border-b border-hairline bg-terminal-grid bg-hero-glow">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:items-center lg:py-24">
        <div className="space-y-6 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-gov-positive/45 bg-gov-positive/12 px-3 py-1 text-xs font-semibold text-gov-positive">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Institutional FX Desk · Demo MT5 &amp; Paper Simulator
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-fg-primary sm:text-5xl">
            Autonomous FX Research, <span className="text-accent-sky">Deterministic Safety.</span>
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-fg-secondary">
            An institutional FX trading and oversight workspace built for dealing-desk teams and
            disciplined traders. Monitor multi-timeframe Bid OHLC charts, review human-in-the-loop
            signal approvals, and enforce hard drawdown breakers backed by a 6-point DemoGuard and
            a 4-state Kill Switch.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/signup"
              className="inline-flex items-center gap-2 rounded-md bg-accent-primary px-5 py-2.5 text-sm font-bold text-on-primary transition-colors hover:bg-accent-primary-hover"
            >
              Get Demo Access
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/overview"
              className="inline-flex items-center gap-2 rounded-md border border-hairline bg-surface-1 px-5 py-2.5 text-sm font-semibold text-fg-primary transition-colors hover:border-accent-sky/60"
            >
              <Terminal className="h-4 w-4 text-accent-sky" aria-hidden="true" />
              Open Console
            </Link>
          </div>

          <dl className="grid grid-cols-3 gap-4 border-t border-hairline pt-6 text-xs">
            <div>
              <dt className="text-fg-muted">Execution Modes</dt>
              <dd className="font-mono-num mt-1 font-semibold text-fg-primary">paper_sim | demo</dd>
            </div>
            <div>
              <dt className="text-fg-muted">Order Lifecycle</dt>
              <dd className="font-mono-num mt-1 font-semibold text-fg-primary">10-State Ledger</dd>
            </div>
            <div>
              <dt className="text-fg-muted">Audit Integrity</dt>
              <dd className="font-mono-num mt-1 font-semibold text-gov-positive">SHA-256 Chain</dd>
            </div>
          </dl>
        </div>

        <div className="lg:col-span-6">
          <HeroTerminalPreview />
        </div>
      </div>
    </section>
  );
}
