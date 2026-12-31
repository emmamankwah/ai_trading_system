import { Link } from 'react-router-dom';
import { ArrowRight, Lock } from 'lucide-react';

export function LandingCtaBanner() {
  return (
    <section className="py-16 sm:py-20">
      <div className="mx-auto max-w-5xl px-4 sm:px-6">
        <div className="flex flex-col items-start justify-between gap-6 rounded-xl border border-[#58A6FF]/35 bg-[#121821] bg-hero-glow p-8 md:flex-row md:items-center">
          <div className="max-w-xl space-y-2">
            <h2 className="text-2xl font-bold tracking-tight text-[#E6EDF3]">
              Ready to explore the demo trading workspace?
            </h2>
            <p className="text-sm text-[#9AA7B4]">
              Create a read-only Demo Viewer account with OTP verification, or sign in with your
              local operator credentials.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/signup"
              className="inline-flex items-center gap-1.5 rounded-md bg-[#58A6FF] px-4 py-2.5 text-xs font-bold text-[#0B0F14] transition-colors hover:bg-[#79B8FF]"
            >
              Create Demo Account
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#2A3444] bg-[#0B0F14] px-4 py-2.5 text-xs font-semibold text-[#E6EDF3] transition-colors hover:border-[#58A6FF]/60"
            >
              <Lock className="h-3.5 w-3.5 text-[#58A6FF]" aria-hidden="true" />
              Operator Sign In
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
