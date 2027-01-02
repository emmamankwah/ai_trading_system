import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertTriangle, HelpCircle, Lock, LogOut, Pause, ShieldAlert, Square } from 'lucide-react';
import { HealthBadge } from '@/components/StatusBadge';
import { ThemeSwitcher } from '@/components/ThemeSwitcher';
import { useLogoutMutation } from '@/hooks/useAuthMutations';
import { useAlerts, useMarketSession } from '@/hooks/useDashboardData';
import { useAppStore } from '@/stores/appStore';
import type { KillSwitchStatus, SessionInfo, SystemHealth } from '@/types/domain';

interface Props {
  health: SystemHealth | undefined;
  killSwitch: KillSwitchStatus | undefined;
  session: SessionInfo | undefined;
  onOpenTrip: () => void;
  onOpenRearm: () => void;
}

export function SafetyHeader({
  health,
  killSwitch,
  session,
  onOpenTrip,
  onOpenRearm,
}: Props) {
  const navigate = useNavigate();
  const logoutMutation = useLogoutMutation();
  const serverOffsetMs = useAppStore((s) => s.serverOffsetMs);
  const offsetWarning = useAppStore((s) => s.offsetWarning);
  const marketSession = useMarketSession();
  const alerts = useAlerts();
  const unackedCount = alerts.data?.filter((a) => !a.acked_at_utc).length ?? 0;
  const [utcTime, setUtcTime] = useState(() => new Date().toISOString().slice(11, 19));

  useEffect(() => {
    const id = window.setInterval(() => {
      const corrected = new Date(Date.now() + serverOffsetMs);
      setUtcTime(corrected.toISOString().slice(11, 19));
    }, 1000);
    return () => window.clearInterval(id);
  }, [serverOffsetMs]);

  const isOperator = session?.role === 'operator' || !session; // Allow trip attempt if unauthenticated/local; server enforces RBAC
  const ksState = killSwitch?.state ?? 'UNKNOWN';

  function renderExecutionPill() {
    if (!health) {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-[#7D8A99]/40 px-2 py-0.5 text-xs text-[#9AA7B4]">
          <HelpCircle className="h-3 w-3" aria-hidden="true" /> MODE UNKNOWN
        </span>
      );
    }
    if (health.execution_mode === 'paper_sim') {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-[#58A6FF]/50 bg-[#58A6FF]/10 px-2 py-0.5 text-xs font-medium text-[#58A6FF]">
          ◇ PAPER SIMULATOR
        </span>
      );
    }
    if (health.execution_mode === 'demo_mt5' && health.demo_verified) {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-[#3FB950]/50 bg-[#3FB950]/10 px-2 py-0.5 text-xs font-medium text-[#3FB950]">
          ◉ MT5 DEMO VERIFIED
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded border border-[#F85149]/50 bg-[#F85149]/10 px-2 py-0.5 text-xs font-medium text-[#F85149]">
        ⚠ MT5 DEMO — UNVERIFIED
      </span>
    );
  }

  function renderKillButton() {
    if (ksState === 'LOCKED_OUT') {
      return (
        <button
          type="button"
          onClick={onOpenRearm}
          disabled={!isOperator}
          className="inline-flex h-8 items-center gap-1.5 rounded bg-[#B62324] px-3 text-xs font-bold text-white hover:bg-[#D1242F] disabled:opacity-50"
        >
          <Lock className="h-3.5 w-3.5" aria-hidden="true" />
          HALTED [LOCKED_OUT] · Re-arm…
        </button>
      );
    }
    if (ksState === 'HALT_NEW_ENTRIES') {
      return (
        <button
          type="button"
          onClick={onOpenTrip}
          disabled={!isOperator}
          className="inline-flex h-8 items-center gap-1.5 rounded bg-[#B62324] px-3 text-xs font-bold text-white hover:bg-[#D1242F] disabled:opacity-50"
        >
          <Pause className="h-3.5 w-3.5" aria-hidden="true" />
          HALTED [HALT_NEW_ENTRIES]
        </button>
      );
    }
    if (ksState === 'EMERGENCY_FLATTEN') {
      return (
        <span className="inline-flex h-8 items-center gap-1.5 rounded bg-[#B62324] px-3 text-xs font-bold text-white">
          <Square className="h-3.5 w-3.5 fill-current" aria-hidden="true" />
          HALTED [EMERGENCY_FLATTEN]
        </span>
      );
    }
    return (
      <button
        type="button"
        onClick={onOpenTrip}
        disabled={!isOperator}
        className="inline-flex h-8 items-center gap-1.5 rounded bg-[#B62324] px-3 text-xs font-bold text-white hover:bg-[#D1242F] disabled:opacity-50"
      >
        <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
        {ksState === 'ARMED'
          ? 'EMERGENCY KILL SWITCH · TRADING ARMED [DEMO]'
          : 'EMERGENCY KILL SWITCH · STATE UNKNOWN'}
      </button>
    );
  }

  return (
    <header className="sticky top-0 z-40 flex h-12 w-full items-center justify-between gap-3 border-b border-[#2A3444] bg-[#1A2230] px-3">
      <div className="flex items-center gap-2.5">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded bg-[#F2C94C] px-2.5 py-1 text-xs font-extrabold tracking-wide text-[#1A1300] hover:bg-[#F5D66B]"
          title="Return to platform landing page"
        >
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
          DEMO MODE ONLY — NO REAL MONEY
        </Link>
        {renderExecutionPill()}
      </div>

      <div className="hidden items-center gap-4 text-xs text-[#9AA7B4] lg:flex">
        <span className="font-mono-num text-[#E6EDF3]">
          {utcTime} UTC {offsetWarning ? '⚠' : ''}
        </span>
        {marketSession.data && (
          <span
            className={`text-[11px] font-medium ${
              marketSession.data.active_blackout ? 'text-[#D29922]' : 'text-[#9AA7B4]'
            }`}
          >
            {marketSession.data.active_blackout
              ? `⚠ ${marketSession.data.active_blackout.label}`
              : marketSession.data.active_sessions.length > 0
                ? marketSession.data.active_sessions.join('/')
                : 'OFF-HOURS'}
          </span>
        )}
        <div className="flex items-center gap-3">
          <Link to="/system?component=mt5">
            <HealthBadge level={health?.leds.mt5 ?? 'UNKNOWN'} label="MT5" />
          </Link>
          <Link to="/system?component=feed">
            <HealthBadge level={health?.leds.feed ?? 'UNKNOWN'} label="Feed" />
          </Link>
          <Link to="/system?component=db">
            <HealthBadge level={health?.leds.db ?? 'UNKNOWN'} label="DB" />
          </Link>
          <Link to="/system?component=risk">
            <HealthBadge level={health?.leds.risk ?? 'UNKNOWN'} label="Risk" />
          </Link>
          {unackedCount > 0 && (
            <Link
              to="/system"
              className="rounded border border-[#D29922]/50 bg-[#D29922]/15 px-1.5 py-0.5 text-[10px] font-semibold text-[#E3B341]"
            >
              {unackedCount} alert{unackedCount === 1 ? '' : 's'}
            </Link>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3">
        {renderKillButton()}
        {session ? (
          <div className="flex items-center gap-2">
            <span className="text-xs text-[#9AA7B4]">
              {session.username} ({session.role})
            </span>
            <button
              type="button"
              onClick={() => {
                void logoutMutation.mutateAsync().finally(() => {
                  navigate('/login', { state: { notice: 'You have been signed out.' } });
                });
              }}
              disabled={logoutMutation.isPending}
              className="inline-flex items-center gap-1 rounded border border-[#2A3444] bg-[#0B0F14] px-2 py-0.5 text-[11px] font-medium text-[#E6EDF3] hover:border-[#58A6FF]/60 disabled:opacity-50"
            >
              <LogOut className="h-3 w-3" aria-hidden="true" />
              Sign out
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2.5 text-xs">
            <Link to="/login" className="text-[#58A6FF] hover:underline">
              Sign in
            </Link>
            <Link
              to="/signup"
              className="rounded border border-[#2A3444] bg-[#0B0F14] px-2 py-0.5 text-[#E6EDF3] hover:border-[#58A6FF]/60"
            >
              Sign up
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
