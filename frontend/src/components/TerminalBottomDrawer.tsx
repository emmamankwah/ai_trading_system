import { useState } from 'react';
import { Link } from 'react-router-dom';
import * as Tabs from '@radix-ui/react-tabs';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { SideBadge, SignedPnl } from '@/components/MarketBadges';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { OrderStatusBadge } from '@/components/StatusBadge';
import {
  useCalendarEvents,
  useOpenPositions,
  useOrders,
  useRiskVerdicts,
} from '@/hooks/useDashboardData';
import { formatUtcShort, formatUtcTime } from '@/lib/decimal';
import type { SessionState } from '@/types/domain';

interface Props {
  session?: SessionState;
}

function impactBadgeClass(impact: string): string {
  const upper = impact.toUpperCase();
  if (upper === 'HIGH') return 'bg-gov-negative/15 text-gov-negative';
  if (upper === 'MEDIUM') return 'bg-gov-warning/15 text-gov-warning';
  return 'bg-hairline text-fg-secondary';
}

/**
 * Collapsible MT5/TradingView-style bottom terminal drawer docked under the main chart.
 */
export function TerminalBottomDrawer({ session }: Props) {
  const [expanded, setExpanded] = useState(true);
  const positions = useOpenPositions();
  const orders = useOrders();
  const calendar = useCalendarEvents();
  const verdicts = useRiskVerdicts();

  const posCount = positions.data?.length ?? 0;
  const ordCount = orders.data?.items.length ?? 0;
  const calCount = calendar.data?.length ?? 0;
  const verdCount = verdicts.data?.items.length ?? 0;

  return (
    <section className="flex shrink-0 flex-col border-t border-hairline bg-surface-1">
      <Tabs.Root defaultValue="calendar" className="flex flex-col">
        <div className="flex h-9 items-center justify-between border-b border-hairline px-2">
          <Tabs.List className="flex items-center gap-1 overflow-x-auto">
            <Tabs.Trigger
              value="positions"
              onClick={() => setExpanded(true)}
              className="shrink-0 rounded px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-fg-secondary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
            >
              Positions ({posCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="orders"
              onClick={() => setExpanded(true)}
              className="shrink-0 rounded px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-fg-secondary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
            >
              Orders ({ordCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="calendar"
              onClick={() => setExpanded(true)}
              className="shrink-0 rounded px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-fg-secondary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
            >
              Calendar ({calCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="verdicts"
              onClick={() => setExpanded(true)}
              className="shrink-0 rounded px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-fg-secondary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
            >
              Risk Verdicts ({verdCount})
            </Tabs.Trigger>
          </Tabs.List>

          <div className="flex shrink-0 items-center gap-2">
            {session?.active_blackout && (
              <span className="hidden rounded border border-gov-warning/45 bg-gov-warning/12 px-2 py-0.5 text-[11px] font-medium text-gov-warning sm:inline">
                {session.active_blackout.label}
              </span>
            )}
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              aria-label={expanded ? 'Collapse terminal drawer' : 'Expand terminal drawer'}
              className="rounded p-1 text-fg-secondary hover:bg-surface-2 hover:text-fg-primary"
            >
              {expanded ? (
                <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
              )}
            </button>
          </div>
        </div>

        {expanded && (
          <div className="h-44 overflow-auto p-2.5">
            <Tabs.Content value="positions">
              {positions.isLoading || positions.error ? (
                <QueryPanelState
                  isLoading={positions.isLoading}
                  error={positions.error}
                  onRetry={() => void positions.refetch()}
                  title="Open Positions"
                />
              ) : !positions.data || positions.data.length === 0 ? (
                <EmptyStateCard message="No open demo positions" />
              ) : (
                <table className="w-full min-w-[580px] text-left text-xs">
                  <thead className="border-b border-hairline text-fg-secondary">
                    <tr>
                      <th className="py-1 pr-3">Symbol</th>
                      <th className="py-1 pr-3">Side</th>
                      <th className="py-1 pr-3 text-right">Lots</th>
                      <th className="py-1 pr-3 text-right">Entry</th>
                      <th className="py-1 pr-3 text-right">SL</th>
                      <th className="py-1 pr-3 text-right">TP</th>
                      <th className="py-1 text-right">Unrealized P&amp;L</th>
                    </tr>
                  </thead>
                  <tbody>
                    {positions.data.map((pos) => (
                      <tr
                        key={pos.position_id}
                        className="border-b border-hairline/60 hover:bg-surface-2/45"
                      >
                        <td className="py-1.5 pr-3 font-medium text-fg-primary">{pos.symbol}</td>
                        <td className="py-1.5 pr-3">
                          <SideBadge side={pos.side} />
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-primary">
                          {pos.remaining_lot}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-primary">
                          {pos.entry_price}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-secondary">
                          {pos.current_sl}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-secondary">
                          {pos.current_tp}
                        </td>
                        <td className="py-1.5 text-right">
                          <SignedPnl value={pos.unrealized_pnl} ccy="USD" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Tabs.Content>

            <Tabs.Content value="orders">
              {orders.isLoading || orders.error ? (
                <QueryPanelState
                  isLoading={orders.isLoading}
                  error={orders.error}
                  onRetry={() => void orders.refetch()}
                  title="Orders"
                />
              ) : !orders.data || orders.data.items.length === 0 ? (
                <EmptyStateCard message="No demo orders recorded yet" />
              ) : (
                <table className="w-full min-w-[600px] text-left text-xs">
                  <thead className="border-b border-hairline text-fg-secondary">
                    <tr>
                      <th className="py-1 pr-3">Client ID</th>
                      <th className="py-1 pr-3">Symbol</th>
                      <th className="py-1 pr-3">Side</th>
                      <th className="py-1 pr-3 text-right">Lots</th>
                      <th className="py-1 pr-3">Status</th>
                      <th className="py-1">Updated (UTC)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {orders.data.items.map((o) => (
                      <tr
                        key={o.order_id}
                        className="border-b border-hairline/60 hover:bg-surface-2/45"
                      >
                        <td className="py-1.5 pr-3 font-mono-num text-fg-primary">
                          {o.client_order_id}
                        </td>
                        <td className="py-1.5 pr-3 font-medium text-fg-primary">{o.symbol}</td>
                        <td className="py-1.5 pr-3">
                          <SideBadge side={o.side} />
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-primary">
                          {o.volume_lots}
                        </td>
                        <td className="py-1.5 pr-3">
                          <OrderStatusBadge status={o.status} />
                        </td>
                        <td className="py-1.5 font-mono-num text-fg-secondary">
                          {formatUtcShort(o.updated_at_utc)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Tabs.Content>

            <Tabs.Content value="calendar">
              {calendar.isLoading || calendar.error ? (
                <QueryPanelState
                  isLoading={calendar.isLoading}
                  error={calendar.error}
                  onRetry={() => void calendar.refetch()}
                  title="Economic Calendar"
                />
              ) : !calendar.data || calendar.data.length === 0 ? (
                <EmptyStateCard message="No economic calendar events loaded yet" />
              ) : (
                <table className="w-full min-w-[700px] text-left text-xs">
                  <thead className="border-b border-hairline text-fg-secondary">
                    <tr>
                      <th className="py-1 pr-3">Time (UTC)</th>
                      <th className="py-1 pr-3">CCY</th>
                      <th className="py-1 pr-3">Impact</th>
                      <th className="py-1 pr-3">Event</th>
                      <th className="py-1 pr-3">Category</th>
                      <th className="py-1 pr-3">Blackout</th>
                      <th className="py-1 pr-3 text-right">Forecast</th>
                      <th className="py-1 pr-3 text-right">Previous</th>
                      <th className="py-1 text-right">Actual</th>
                    </tr>
                  </thead>
                  <tbody>
                    {calendar.data.map((ev) => (
                      <tr
                        key={ev.event_id}
                        className="border-b border-hairline/60 hover:bg-surface-2/45"
                      >
                        <td className="py-1.5 pr-3 font-mono-num text-fg-secondary">
                          {formatUtcShort(ev.scheduled_time_utc)}
                        </td>
                        <td className="py-1.5 pr-3 font-semibold text-fg-primary">{ev.currency}</td>
                        <td className="py-1.5 pr-3">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[11px] font-semibold uppercase ${impactBadgeClass(ev.impact)}`}
                          >
                            {ev.impact}
                          </span>
                        </td>
                        <td className="py-1.5 pr-3 text-fg-primary">{ev.title}</td>
                        <td className="py-1.5 pr-3 text-fg-secondary">{ev.category}</td>
                        <td className="py-1.5 pr-3 font-mono-num text-fg-secondary">
                          {ev.blackout_start_utc && ev.blackout_end_utc
                            ? `${formatUtcTime(ev.blackout_start_utc)}–${formatUtcTime(ev.blackout_end_utc)}`
                            : '—'}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-secondary">
                          {ev.forecast ?? '—'}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-secondary">
                          {ev.previous ?? '—'}
                        </td>
                        <td className="py-1.5 text-right font-mono-num text-fg-primary">
                          {ev.actual ?? '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Tabs.Content>

            <Tabs.Content value="verdicts">
              {verdicts.isLoading || verdicts.error ? (
                <QueryPanelState
                  isLoading={verdicts.isLoading}
                  error={verdicts.error}
                  onRetry={() => void verdicts.refetch()}
                  title="Risk Verdicts"
                />
              ) : !verdicts.data || verdicts.data.items.length === 0 ? (
                <EmptyStateCard message="No risk decisions recorded yet" />
              ) : (
                <table className="w-full min-w-[600px] text-left text-xs">
                  <thead className="border-b border-hairline text-fg-secondary">
                    <tr>
                      <th className="py-1 pr-3">Time (UTC)</th>
                      <th className="py-1 pr-3">Pair</th>
                      <th className="py-1 pr-3">Side</th>
                      <th className="py-1 pr-3">Verdict</th>
                      <th className="py-1 pr-3">Code</th>
                      <th className="py-1 pr-3 text-right">Lots</th>
                      <th className="py-1 text-right">Inspect</th>
                    </tr>
                  </thead>
                  <tbody>
                    {verdicts.data.items.map((v) => (
                      <tr
                        key={v.decision_id}
                        className="border-b border-hairline/60 hover:bg-surface-2/45"
                      >
                        <td className="py-1.5 pr-3 font-mono-num text-fg-secondary">
                          {formatUtcShort(v.decided_at_utc)}
                        </td>
                        <td className="py-1.5 pr-3 font-medium text-fg-primary">{v.symbol}</td>
                        <td className="py-1.5 pr-3">
                          <SideBadge side={v.side} />
                        </td>
                        <td
                          className={`py-1.5 pr-3 font-semibold ${
                            v.verdict === 'APPROVED' ? 'text-gov-positive' : 'text-gov-negative'
                          }`}
                        >
                          {v.verdict}
                        </td>
                        <td className="py-1.5 pr-3 font-mono-num text-fg-secondary">
                          {v.primary_code ?? '—'}
                        </td>
                        <td className="py-1.5 pr-3 text-right font-mono-num text-fg-primary">
                          {v.approved_lot_size ?? '—'}
                        </td>
                        <td className="py-1.5 text-right">
                          <Link
                            to={`?inspect=${v.correlation_id}`}
                            className="text-accent-sky hover:underline"
                          >
                            Inspect ↗
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Tabs.Content>
          </div>
        )}
      </Tabs.Root>
    </section>
  );
}
