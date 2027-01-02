import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import {
  Activity,
  BarChart3,
  Bot,
  ChevronLeft,
  ChevronRight,
  Home,
  Layers,
  Menu,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react';
import { InspectorDrawer } from '@/components/InspectorDrawer';
import { KillSwitchRearmDialog } from '@/components/KillSwitchRearmDialog';
import { KillSwitchTripDialog } from '@/components/KillSwitchTripDialog';
import { SafetyHeader } from '@/components/SafetyHeader';
import { ToastStack } from '@/components/ToastStack';
import { DashboardWsClient, getQueryKeysForDashboardEvent } from '@/lib/ws';
import {
  useKillSwitch,
  useOpenPositions,
  useSessionMe,
  useSystemHealth,
} from '@/hooks/useDashboardData';
import { useAppStore } from '@/stores/appStore';

const NAV_ITEMS = [
  { to: '/overview', label: 'Overview', icon: Home },
  { to: '/markets', label: 'Markets', icon: Activity },
  { to: '/intelligence', label: 'Intelligence', icon: Bot },
  { to: '/risk', label: 'Risk Console', icon: ShieldCheck },
  { to: '/positions', label: 'Positions', icon: Layers },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/system', label: 'System & Audit', icon: Settings },
];

export function Layout() {
  const location = useLocation();
  const isMarkets = location.pathname.startsWith('/markets');
  const queryClient = useQueryClient();
  const navCollapsed = useAppStore((s) => s.navCollapsed);
  const toggleNavCollapsed = useAppStore((s) => s.toggleNavCollapsed);
  const shortcutsEnabled = useAppStore((s) => s.shortcutsEnabled);
  const degraded = useAppStore((s) => s.degraded);
  const assertiveAnnouncement = useAppStore((s) => s.assertiveAnnouncement);
  const politeAnnouncement = useAppStore((s) => s.politeAnnouncement);

  const [tripOpen, setTripOpen] = useState(false);
  const [rearmOpen, setRearmOpen] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const health = useSystemHealth();
  const killSwitch = useKillSwitch(degraded);
  const session = useSessionMe();
  const openPositions = useOpenPositions();

  // Start live WebSocket clients for dashboard and market channels when authenticated
  useEffect(() => {
    if (!session.data) return;
    const dashboardWs = new DashboardWsClient('dashboard', (eventType, payload) => {
      if (eventType === 'system.killswitch.changed' && payload) {
        queryClient.setQueryData(['safety', 'killSwitch'], payload);
        return;
      }
      const keys = getQueryKeysForDashboardEvent(eventType);
      for (const key of keys) {
        void queryClient.invalidateQueries({ queryKey: key });
      }
    });
    const marketWs = new DashboardWsClient('market');
    dashboardWs.start();
    marketWs.start();
    return () => {
      dashboardWs.stop();
      marketWs.stop();
    };
  }, [session.data, queryClient]);

  // Ctrl+Shift+K opens Kill Switch trip dialog (never auto-submits) when shortcuts enabled
  useEffect(() => {
    if (!shortcutsEnabled) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setTripOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [shortcutsEnabled]);

  // Hard invariant check (spec §4.7 / T-04)
  const rawHealth = health.data as (typeof health.data & { live_trading_enabled?: unknown }) | undefined;
  const liveFlagViolated = rawHealth && rawHealth.live_trading_enabled !== false;

  const ksState = killSwitch.data?.state;
  const showHaltedBanner = ksState && ksState !== 'ARMED';

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-fg-primary">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-accent-primary focus:px-3 focus:py-1.5 focus:text-xs focus:font-bold focus:text-on-primary"
      >
        Skip to main content
      </a>

      <SafetyHeader
        health={health.data}
        killSwitch={killSwitch.data}
        session={session.data}
        onOpenTrip={() => setTripOpen(true)}
        onOpenRearm={() => setRearmOpen(true)}
      />

      {liveFlagViolated && (
        <div
          role="alert"
          className="border-b border-gov-negative bg-kill-bg px-4 py-3 text-sm font-bold text-on-kill"
        >
          SAFETY INVARIANT VIOLATED — live_trading_enabled is not false. Do not trade; trip Kill
          Switch immediately.
        </div>
      )}

      {showHaltedBanner && (
        <div
          role="alert"
          className="border-b border-gov-negative/55 bg-kill-bg/90 px-4 py-2 text-xs font-semibold text-on-kill"
        >
          TRADING HALTED — {ksState} since {killSwitch.data?.updated_at_utc} (
          {killSwitch.data?.trigger_source ?? 'system'}:{' '}
          {killSwitch.data?.trigger_reason ?? 'no reason'})
        </div>
      )}

      {degraded && (
        <div className="border-b border-gov-warning/50 bg-gov-warning/12 px-4 py-2 text-xs font-medium text-gov-warning">
          LIVE UPDATES LOST — DEGRADED MODE. Figures may be stale. Approvals and manual close
          disabled. Kill switch remains available over REST.
        </div>
      )}

      {/* Mobile <768px notice + compact navigation toggle */}
      <div className="border-b border-hairline bg-surface-1 md:hidden">
        <div className="flex items-center justify-between gap-2 px-4 py-2.5 text-xs text-fg-secondary">
          <span>Use a desktop (≥1024px) or tablet (≥768px, read-only) viewport.</span>
          <button
            type="button"
            aria-expanded={mobileNavOpen}
            aria-controls="mobile-nav"
            onClick={() => setMobileNavOpen((prev) => !prev)}
            className="inline-flex shrink-0 items-center gap-1 rounded border border-hairline bg-surface-2 px-2 py-1 text-xs font-medium text-fg-primary hover:border-accent-sky/60"
          >
            {mobileNavOpen ? (
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Menu className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            Menu
          </button>
        </div>
        {mobileNavOpen && (
          <nav
            id="mobile-nav"
            aria-label="Mobile navigation"
            className="grid grid-cols-2 gap-1 border-t border-hairline p-2"
          >
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded px-2.5 py-2 text-xs font-medium transition-colors ${
                    isActive
                      ? 'bg-surface-2 text-accent-sky'
                      : 'text-fg-secondary hover:bg-surface-2 hover:text-fg-primary'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        )}
      </div>

      {/* Tablet 768-1023px read-only notice */}
      <div className="hidden border-b border-hairline bg-surface-1 px-4 py-1.5 text-xs text-fg-secondary md:block lg:hidden">
        Tablet read-only mode — Operator actions require desktop (≥1024px).
      </div>

      <div className="flex flex-1">
        <nav
          aria-label="Primary navigation"
          className={`hidden shrink-0 flex-col border-r border-hairline bg-surface-1 md:flex ${
            navCollapsed ? 'w-14' : 'w-52'
          }`}
        >
          <div className="flex-1 space-y-1 p-2">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                aria-label={navCollapsed ? label : undefined}
                title={navCollapsed ? label : undefined}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded px-2.5 py-2 text-xs font-medium transition-colors ${
                    navCollapsed ? 'justify-center' : ''
                  } ${
                    isActive
                      ? 'bg-surface-2 text-accent-sky'
                      : 'text-fg-secondary hover:bg-surface-2 hover:text-fg-primary'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                {!navCollapsed && <span>{label}</span>}
              </NavLink>
            ))}
          </div>
          <button
            type="button"
            onClick={toggleNavCollapsed}
            aria-label={navCollapsed ? 'Expand navigation' : 'Collapse navigation'}
            title={navCollapsed ? 'Expand navigation' : 'Collapse navigation'}
            className="flex items-center justify-center border-t border-hairline p-2.5 text-fg-secondary hover:bg-surface-2 hover:text-fg-primary"
          >
            {navCollapsed ? (
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </nav>

        <main id="main-content" className={`flex-1 overflow-x-auto ${isMarkets ? 'p-0' : 'p-5'}`}>
          <Outlet />
        </main>
      </div>

      <KillSwitchTripDialog
        open={tripOpen}
        onOpenChange={setTripOpen}
        currentState={killSwitch.data}
        openPositionsCount={openPositions.data?.length ?? 0}
      />
      <KillSwitchRearmDialog open={rearmOpen} onOpenChange={setRearmOpen} />
      <InspectorDrawer />
      <ToastStack />

      {/* Screen-reader live regions (spec §8.3) */}
      <div id="a11y-assertive" aria-live="assertive" role="alert" className="sr-only">
        {assertiveAnnouncement}
      </div>
      <div id="a11y-polite" aria-live="polite" className="sr-only">
        {politeAnnouncement}
      </div>
    </div>
  );
}
