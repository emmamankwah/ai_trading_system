import { Link } from 'react-router-dom';
import { ArrowRight, ShieldCheck, Terminal } from 'lucide-react';
import { HeroTerminalPreview } from '@/components/landing/HeroTerminalPreview';

export function LandingHero() {
  return (
    <section className="relative overflow-hidden border-b border-[#2A3444] bg-terminal-grid bg-hero-glow">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:items-center lg:py-24">
        <div className="space-y-6 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#3FB950]/40 bg-[#3FB950]/10 px-3 py-1 text-xs font-semibold text-[#3FB950]">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            4-Zone Isolation · Demo MT5 &amp; Paper Simulator
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-[#E6EDF3] sm:text-5xl">
            Autonomous FX Research, <span className="text-[#58A6FF]">Deterministic Safety.</span>
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-[#9AA7B4]">
            A multi-agent Forex platform built on Python, FastAPI, PostgreSQL, React, and MetaTrader
            5. AI agents propose insights — never orders. Every execution boundary is guarded by
            hard-coded risk rules, a 6-point DemoGuard, and a 4-state Kill Switch.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/signup"
              className="inline-flex items-center gap-2 rounded-md bg-[#58A6FF] px-5 py-2.5 text-sm font-bold text-[#0B0F14] transition-colors hover:bg-[#79B8FF]"
            >
              Get Demo Access
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/overview"
              className="inline-flex items-center gap-2 rounded-md border border-[#2A3444] bg-[#121821] px-5 py-2.5 text-sm font-semibold text-[#E6EDF3] transition-colors hover:border-[#58A6FF]/60"
            >
              <Terminal className="h-4 w-4 text-[#58A6FF]" aria-hidden="true" />
              Open Console
            </Link>
          </div>

          <dl className="grid grid-cols-3 gap-4 border-t border-[#2A3444] pt-6 text-xs">
            <div>
              <dt className="text-[#7D8A99]">Execution Modes</dt>
              <dd className="font-mono-num mt-1 font-semibold text-[#E6EDF3]">paper_sim | demo</dd>
            </div>
            <div>
              <dt className="text-[#7D8A99]">Order Lifecycle</dt>
              <dd className="font-mono-num mt-1 font-semibold text-[#E6EDF3]">10-State Ledger</dd>
            </div>
            <div>
              <dt className="text-[#7D8A99]">Audit Integrity</dt>
              <dd className="font-mono-num mt-1 font-semibold text-[#3FB950]">SHA-256 Chain</dd>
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
