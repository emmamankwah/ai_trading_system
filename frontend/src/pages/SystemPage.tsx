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

export function SystemPage() {
  const health = useSystemHealth();
  const alerts = useAlerts();
  const audit = useAuditEvents(null);
  const session = useSessionMe();
  const ackAlert = useAckAlertMutation();
  const isOperator = session.data?.role === 'operator';

  return (
    <div className="space-y-5">
      <h1 className="text-lg font-semibold text-[#E6EDF3]">System Health, Alerts &amp; Audit Trail</h1>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-md border border-[#3FB950]/40 bg-[#121821] p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#3FB950]">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <span>LIVE_TRADING_ENABLED = false</span>
          </div>
          <p className="mt-1 text-xs text-[#9AA7B4]">
            Live trading is architecturally excluded. No UI control, enum, or credential slot can
            enable real-money execution.
          </p>
        </section>

        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">MT5 Demo Verification</h2>
            {health.data && (
              <span
                className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${
                  health.data.demo_verified
                    ? 'bg-[#3FB950]/15 text-[#3FB950]'
                    : 'bg-[#2A3444] text-[#9AA7B4]'
                }`}
              >
                {health.data.demo_verified ? 'VERIFIED' : 'UNVERIFIED'}
              </span>
            )}
          </div>
          {health.data ? (
            <div className="mt-2 space-y-2 text-xs text-[#9AA7B4]">
              <div className="flex flex-wrap gap-x-5 gap-y-1">
                <div>
                  Login (masked):{' '}
                  <span className="font-mono-num text-[#E6EDF3]">
                    {health.data.account_login_masked ?? '—'}
                  </span>
                </div>
                <div>
                  Margin mode:{' '}
                  <span className="font-mono-num text-[#E6EDF3]">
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
                      className="flex items-center justify-between rounded border border-[#2A3444] bg-[#0B0F14] px-2 py-1 text-[11px]"
                    >
                      <span className="truncate text-[#C9D4DF]">{item.check}</span>
                      {item.passed ? (
                        <Check className="h-3.5 w-3.5 shrink-0 text-[#3FB950]" aria-hidden="true" />
                      ) : (
                        <X className="h-3.5 w-3.5 shrink-0 text-[#F85149]" aria-hidden="true" />
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p className="mt-2 text-xs text-[#7D8A99]">
              Awaiting /api/v1/system/health (Phase 1/4).
            </p>
          )}
        </section>
      </div>

      <ReconciliationStatusCard reconciliation={health.data?.reconciliation} />

      <Tabs.Root defaultValue="health" className="space-y-4">
        <Tabs.List className="flex gap-2 border-b border-[#2A3444] pb-2">
          <Tabs.Trigger
            value="health"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
          >
            Components
          </Tabs.Trigger>
          <Tabs.Trigger
            value="alerts"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
          >
            Alerts
          </Tabs.Trigger>
          <Tabs.Trigger
            value="audit"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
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
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-2">Component</th>
                  <th className="py-2">State</th>
                  <th className="py-2">Last Heartbeat (UTC)</th>
                  <th className="py-2">Detail</th>
                </tr>
              </thead>
              <tbody>
                {health.data?.components.map((c) => (
                  <tr key={c.id} className="border-b border-[#2A3444]/60">
                    <td className="py-2 font-medium">{c.label}</td>
                    <td className="py-2">
                      <HealthBadge level={c.level} label={c.level} />
                    </td>
                    <td className="py-2 font-mono-num text-[#9AA7B4]">
                      {formatUtcShort(c.last_heartbeat_utc)}
                    </td>
                    <td className="py-2 text-[#9AA7B4]">{c.detail ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Tabs.Content>

        <Tabs.Content value="alerts">
          <QueryPanelState isLoading={alerts.isLoading} error={alerts.error} title="Alerts" />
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
                  className="rounded border border-[#2A3444] bg-[#121821] p-3 text-xs"
                >
                  <div className="flex justify-between font-mono-num text-[#9AA7B4]">
                    <span>
                      #{ev.seq_id} · {ev.event_type}
                    </span>
                    <span>{formatUtcShort(ev.occurred_at_utc)}</span>
                  </div>
                  <pre className="mt-1 overflow-x-auto text-[11px] text-[#E6EDF3]">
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
