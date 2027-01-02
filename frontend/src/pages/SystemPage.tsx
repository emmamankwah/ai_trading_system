import { useSearchParams } from 'react-router-dom';
import * as Tabs from '@radix-ui/react-tabs';
import { Check, Lock, X } from 'lucide-react';
import { AlertsFeedPanel } from '@/components/system/AlertsFeedPanel';
import { ReconciliationStatusCard } from '@/components/system/ReconciliationStatusCard';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { HealthBadge } from '@/components/StatusBadge';
import {
  useAlerts,
  useAuditEvents,
  useSessionMe,
  useSystemHealth,
} from '@/hooks/useDashboardData';
import { useAckAlertMutation } from '@/hooks/useTradingMutations';
import { formatUtcShort } from '@/lib/decimal';

const VALID_TABS = new Set(['health', 'alerts', 'audit']);

export function SystemPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get('tab');
  const componentParam = searchParams.get('component')?.toLowerCase() ?? '';
  const activeTab = rawTab && VALID_TABS.has(rawTab) ? rawTab : 'health';

  const health = useSystemHealth();
  const alerts = useAlerts();
  const audit = useAuditEvents(null);
  const session = useSessionMe();
  const ackAlert = useAckAlertMutation();
  const isOperator = session.data?.role === 'operator';

  function handleTabChange(nextTab: string) {
    const next = new URLSearchParams(searchParams);
    next.set('tab', nextTab);
    if (nextTab !== 'health') {
      next.delete('component');
    }
    setSearchParams(next, { replace: true });
  }

  return (
    <div className="space-y-5">
      <h1 className="text-lg font-semibold text-fg-primary">System Health, Alerts &amp; Audit Trail</h1>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-gov-positive/45 bg-surface-1 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-gov-positive">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <span>LIVE_TRADING_ENABLED = false</span>
          </div>
          <p className="mt-1 text-xs text-fg-secondary">
            Live trading is architecturally excluded. No UI control, enum, or credential slot can
            enable real-money execution.
          </p>
        </section>

        <section className="rounded-md border border-hairline bg-surface-1 p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-fg-primary">MT5 Demo Verification</h2>
            {health.data && (
              <span
                className={`rounded px-2 py-0.5 text-[11px] font-semibold uppercase ${
                  health.data.demo_verified
                    ? 'bg-gov-positive/15 text-gov-positive'
                    : 'bg-hairline text-fg-secondary'
                }`}
              >
                {health.data.demo_verified ? 'VERIFIED' : 'UNVERIFIED'}
              </span>
            )}
          </div>
          {health.data ? (
            <div className="mt-2 space-y-2 text-xs text-fg-secondary">
              <div className="flex flex-wrap gap-x-5 gap-y-1">
                <div>
                  Login (masked):{' '}
                  <span className="font-mono-num text-fg-primary">
                    {health.data.account_login_masked ?? '—'}
                  </span>
                </div>
                <div>
                  Margin mode:{' '}
                  <span className="font-mono-num text-fg-primary">
                    {health.data.margin_mode ?? '—'}
                  </span>
                </div>
                <div>
                  Reconciliation: {health.data.reconciliation.status} (
                  {formatUtcShort(health.data.reconciliation.last_run_utc)})
                </div>
              </div>
              {health.data.demo_verification && health.data.demo_verification.length > 0 && (
                <div className="grid grid-cols-1 gap-1.5 pt-1 sm:grid-cols-2">
                  {health.data.demo_verification.map((item) => (
                    <div
                      key={item.check}
                      className="flex items-center justify-between rounded border border-hairline bg-canvas px-2 py-1 text-[11px]"
                    >
                      <span className="truncate text-fg-primary">{item.check}</span>
                      <span className="inline-flex shrink-0 items-center">
                        {item.passed ? (
                          <>
                            <Check className="h-3.5 w-3.5 text-gov-positive" aria-hidden="true" />
                            <span className="sr-only">Passed</span>
                          </>
                        ) : (
                          <>
                            <X className="h-3.5 w-3.5 text-gov-negative" aria-hidden="true" />
                            <span className="sr-only">Failed</span>
                          </>
                        )}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p className="mt-2 text-xs text-fg-muted">
              Awaiting /api/v1/system/health (Phase 1/4).
            </p>
          )}
        </section>
      </div>

      <ReconciliationStatusCard reconciliation={health.data?.reconciliation} />

      <Tabs.Root value={activeTab} onValueChange={handleTabChange} className="space-y-4">
        <Tabs.List className="flex flex-wrap gap-2 border-b border-hairline pb-2">
          <Tabs.Trigger
            value="health"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Components
          </Tabs.Trigger>
          <Tabs.Trigger
            value="alerts"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Alerts
          </Tabs.Trigger>
          <Tabs.Trigger
            value="audit"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Immutable Audit Trail
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="health">
          {health.isLoading || health.error ? (
            <QueryPanelState
              isLoading={health.isLoading}
              error={health.error}
              onRetry={() => void health.refetch()}
              title="System Components"
            />
          ) : (
            <div className="overflow-x-auto rounded-md border border-hairline bg-surface-1 p-3">
              <table className="w-full min-w-[600px] text-left text-xs">
                <thead className="border-b border-hairline text-fg-secondary">
                  <tr>
                    <th className="py-2 pr-3">Component</th>
                    <th className="py-2 pr-3">State</th>
                    <th className="py-2 pr-3">Last Heartbeat (UTC)</th>
                    <th className="py-2">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {health.data?.components.map((c) => {
                    const isFocused = Boolean(
                      componentParam &&
                        (c.id.toLowerCase() === componentParam ||
                          c.label.toLowerCase().includes(componentParam)),
                    );
                    return (
                      <tr
                        key={c.id}
                        className={`border-b border-hairline/60 transition-colors ${
                          isFocused
                            ? 'bg-surface-2 ring-1 ring-inset ring-accent-sky/60'
                            : 'hover:bg-surface-2/45'
                        }`}
                      >
                        <td className="py-2 pr-3 pl-2 font-medium text-fg-primary">
                          <span className="inline-flex items-center gap-2">
                            {c.label}
                            {isFocused && (
                              <span className="rounded border border-accent-sky/50 bg-accent-sky/12 px-1.5 py-0.5 text-[11px] font-semibold text-accent-sky">
                                Focused
                              </span>
                            )}
                          </span>
                        </td>
                        <td className="py-2 pr-3">
                          <HealthBadge level={c.level} label={c.level} />
                        </td>
                        <td className="py-2 pr-3 font-mono-num text-fg-secondary">
                          {formatUtcShort(c.last_heartbeat_utc)}
                        </td>
                        <td className="py-2 text-fg-secondary">{c.detail ?? '—'}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>

        <Tabs.Content value="alerts">
          <QueryPanelState
            isLoading={alerts.isLoading}
            error={alerts.error}
            onRetry={() => void alerts.refetch()}
            title="Alerts"
          />
          {alerts.data && (
            <AlertsFeedPanel
              alerts={alerts.data}
              canAck={isOperator}
              isSubmitting={ackAlert.isPending}
              onAck={(id) => ackAlert.mutate(id)}
            />
          )}
        </Tabs.Content>

        <Tabs.Content value="audit">
          <QueryPanelState
            isLoading={audit.isLoading}
            error={audit.error}
            onRetry={() => void audit.refetch()}
            title="Immutable Audit Log"
          />
          {audit.data && audit.data.items.length === 0 && (
            <EmptyStateCard message="No audit events recorded yet" />
          )}
          {audit.data && audit.data.items.length > 0 && (
            <div className="space-y-2">
              {audit.data.items.map((ev) => (
                <div
                  key={ev.seq_id}
                  className="rounded border border-hairline bg-surface-1 p-3 text-xs"
                >
                  <div className="flex justify-between font-mono-num text-fg-secondary">
                    <span>
                      #{ev.seq_id} · {ev.event_type}
                    </span>
                    <span>{formatUtcShort(ev.occurred_at_utc)}</span>
                  </div>
                  <pre className="mt-1 overflow-x-auto text-[11px] text-fg-primary">
                    {JSON.stringify(ev.payload, null, 2)}
                  </pre>
                </div>
              ))}
            </div>
          )}
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
