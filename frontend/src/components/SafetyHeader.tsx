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
        <span className="inline-flex shrink-0 items-center gap-1 rounded border border-fg-muted/45 px-2 py-0.5 text-xs whitespace-nowrap text-fg-secondary">
          <HelpCircle className="h-3 w-3 shrink-0" aria-hidden="true" />
          <span className="hidden sm:inline">MODE </span>UNKNOWN
        </span>
      );
    }
    if (health.execution_mode === 'paper_sim') {
      return (
        <span className="inline-flex shrink-0 items-center gap-1 rounded border border-accent-sky/45 bg-accent-sky/12 px-2 py-0.5 text-xs font-medium whitespace-nowrap text-accent-sky">
          ◇ <span className="hidden sm:inline">PAPER </span>SIM<span className="hidden xl:inline">ULATOR</span>
        </span>
      );
    }
    if (health.execution_mode === 'demo_mt5' && health.demo_verified) {
      return (
        <span className="inline-flex shrink-0 items-center gap-1 rounded border border-gov-positive/45 bg-gov-positive/12 px-2 py-0.5 text-xs font-medium whitespace-nowrap text-gov-positive">
          ◉ MT5 DEMO<span className="hidden xl:inline"> VERIFIED</span>
        </span>
      );
    }
    return (
      <span className="inline-flex shrink-0 items-center gap-1 rounded border border-gov-negative/50 bg-gov-negative/12 px-2 py-0.5 text-xs font-medium whitespace-nowrap text-gov-negative">
        ⚠ MT5<span className="hidden xl:inline"> DEMO —</span> UNVERIFIED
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
          className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded bg-kill-bg px-2.5 text-xs font-bold whitespace-nowrap text-on-kill hover:bg-kill-bg-hover disabled:opacity-50 xl:px-3"
        >
          <Lock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            HALTED<span className="hidden xl:inline"> [LOCKED_OUT]</span> · Re-arm…
          </span>
        </button>
      );
    }
    if (ksState === 'HALT_NEW_ENTRIES') {
      return (
        <button
          type="button"
          onClick={onOpenTrip}
          disabled={!isOperator}
          className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded bg-kill-bg px-2.5 text-xs font-bold whitespace-nowrap text-on-kill hover:bg-kill-bg-hover disabled:opacity-50 xl:px-3"
        >
          <Pause className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            HALTED<span className="hidden xl:inline"> [HALT_NEW_ENTRIES]</span>
          </span>
        </button>
      );
    }
    if (ksState === 'EMERGENCY_FLATTEN') {
      return (
        <span className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded bg-kill-bg px-2.5 text-xs font-bold whitespace-nowrap text-on-kill xl:px-3">
          <Square className="h-3.5 w-3.5 shrink-0 fill-current" aria-hidden="true" />
          <span>
            HALTED<span className="hidden xl:inline"> [EMERGENCY_FLATTEN]</span>
          </span>
        </span>
      );
    }
    return (
      <button
        type="button"
        onClick={onOpenTrip}
        disabled={!isOperator}
        className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded border border-gov-negative/70 bg-kill-bg/15 px-2.5 text-xs font-bold whitespace-nowrap text-kill-armed-fg transition-colors hover:bg-kill-bg hover:text-on-kill disabled:opacity-50 xl:px-3"
      >
        <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>
          <span className="hidden xl:inline">EMERGENCY </span>KILL SWITCH ·{' '}
          {ksState === 'ARMED' ? (
            <>
              <span className="hidden xl:inline">TRADING </span>ARMED
              <span className="hidden xl:inline"> [DEMO]</span>
            </>
          ) : (
            'UNKNOWN'
          )}
        </span>
      </button>
    );
  }

  return (
    <header className="sticky top-0 z-40 flex h-12 w-full items-center justify-between gap-2 border-b border-hairline bg-surface-2 px-3 xl:gap-3">
      <div className="flex min-w-0 items-center gap-2 xl:gap-2.5">
        <Link
          to="/"
          className="inline-flex shrink-0 items-center gap-1.5 rounded border border-gov-warning/55 bg-gov-warning/12 px-2 py-1 text-xs font-bold tracking-wide whitespace-nowrap text-gov-warning transition-colors hover:bg-gov-warning/20 xl:px-2.5"
          title="Return to platform landing page"
        >
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            DEMO MODE ONLY<span className="hidden xl:inline"> — NO REAL MONEY</span>
          </span>
        </Link>
        {renderExecutionPill()}
      </div>

      <div className="hidden shrink-0 items-center gap-3 text-xs text-fg-secondary lg:flex xl:gap-4">
        <span className="font-mono-num whitespace-nowrap text-fg-primary">
          {utcTime} UTC {offsetWarning ? '⚠' : ''}
        </span>
        {marketSession.data && (
          <span
            className={`hidden text-[11px] font-medium whitespace-nowrap xl:inline ${
              marketSession.data.active_blackout ? 'text-gov-warning' : 'text-fg-secondary'
            }`}
          >
            {marketSession.data.active_blackout
              ? `⚠ ${marketSession.data.active_blackout.label}`
              : marketSession.data.active_sessions.length > 0
                ? marketSession.data.active_sessions.join('/')
                : 'OFF-HOURS'}
          </span>
        )}
        <div className="flex items-center gap-2 xl:gap-3">
          <Link to="/system?component=mt5" className="hover:opacity-85">
            <HealthBadge level={health?.leds.mt5 ?? 'UNKNOWN'} label="MT5" />
          </Link>
          <Link to="/system?component=feed" className="hover:opacity-85">
            <HealthBadge level={health?.leds.feed ?? 'UNKNOWN'} label="Feed" />
          </Link>
          <Link to="/system?component=db" className="hover:opacity-85">
            <HealthBadge level={health?.leds.db ?? 'UNKNOWN'} label="DB" />
          </Link>
          <Link to="/system?component=risk" className="hover:opacity-85">
            <HealthBadge level={health?.leds.risk ?? 'UNKNOWN'} label="Risk" />
          </Link>
          {unackedCount > 0 && (
            <Link
              to="/system?tab=alerts"
              className="shrink-0 rounded border border-gov-warning/55 bg-gov-warning/14 px-1.5 py-0.5 text-[11px] font-semibold whitespace-nowrap text-gov-warning hover:bg-gov-warning/22"
            >
              {unackedCount} alert{unackedCount === 1 ? '' : 's'}
            </Link>
          )}
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2 xl:gap-2.5">
        <ThemeSwitcher compact />
        {renderKillButton()}
        {session ? (
          <div className="flex shrink-0 items-center gap-2">
            <span
              className="hidden max-w-[120px] truncate text-xs text-fg-secondary sm:inline"
              title={`${session.username} (${session.role})`}
            >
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
              className="inline-flex shrink-0 items-center gap-1 rounded border border-hairline bg-canvas px-2 py-1 text-[11px] font-medium whitespace-nowrap text-fg-primary hover:border-accent-sky/60 disabled:opacity-50"
            >
              <LogOut className="h-3 w-3 shrink-0" aria-hidden="true" />
              Sign out
            </button>
          </div>
        ) : (
          <div className="flex shrink-0 items-center gap-2 text-xs whitespace-nowrap">
            <Link to="/login" className="text-accent-sky hover:underline">
              Sign in
            </Link>
            <Link
              to="/signup"
              className="rounded border border-hairline bg-canvas px-2 py-1 text-fg-primary hover:border-accent-sky/60"
            >
              Sign up
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
