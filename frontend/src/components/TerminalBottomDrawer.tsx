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
  if (upper === 'HIGH') return 'bg-[#F85149]/15 text-[#F85149]';
  if (upper === 'MEDIUM') return 'bg-[#D29922]/15 text-[#D29922]';
  return 'bg-[#2A3444] text-[#9AA7B4]';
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
    <section className="flex shrink-0 flex-col border-t border-[#2A3444] bg-[#0E141C]">
      <Tabs.Root defaultValue="calendar" className="flex flex-col">
        <div className="flex h-9 items-center justify-between border-b border-[#2A3444] px-2">
          <Tabs.List className="flex items-center gap-1">
            <Tabs.Trigger
              value="positions"
              onClick={() => setExpanded(true)}
              className="rounded px-2.5 py-1 text-[11px] font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
            >
              Positions ({posCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="orders"
              onClick={() => setExpanded(true)}
              className="rounded px-2.5 py-1 text-[11px] font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
            >
              Orders ({ordCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="calendar"
              onClick={() => setExpanded(true)}
              className="rounded px-2.5 py-1 text-[11px] font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
            >
              Calendar ({calCount})
            </Tabs.Trigger>
            <Tabs.Trigger
              value="verdicts"
              onClick={() => setExpanded(true)}
              className="rounded px-2.5 py-1 text-[11px] font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
            >
              Risk Verdicts ({verdCount})
            </Tabs.Trigger>
          </Tabs.List>

          <div className="flex items-center gap-2">
            {session?.active_blackout && (
              <span className="hidden rounded border border-[#D29922]/40 bg-[#D29922]/15 px-2 py-0.5 text-[10px] font-medium text-[#D29922] sm:inline">
                {session.active_blackout.label}
              </span>
            )}
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              aria-label={expanded ? 'Collapse terminal drawer' : 'Expand terminal drawer'}
              className="rounded p-1 text-[#9AA7B4] hover:bg-[#1A2230] hover:text-[#E6EDF3]"
            >
              {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>

        {expanded && (
          <div className="h-48 overflow-auto p-2.5">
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
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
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
                      <tr key={pos.position_id} className="border-b border-[#1D2633]">
                        <td className="py-1 pr-3 font-medium">{pos.symbol}</td>
                        <td className="py-1 pr-3">{pos.side}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">{pos.remaining_lot}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">{pos.entry_price}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">{pos.current_sl}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">{pos.current_tp}</td>
                        <td className="py-1 text-right font-mono-num">{pos.unrealized_pnl}</td>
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
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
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
                      <tr key={o.order_id} className="border-b border-[#1D2633]">
                        <td className="py-1 pr-3 font-mono-num">{o.client_order_id}</td>
                        <td className="py-1 pr-3">{o.symbol}</td>
                        <td className="py-1 pr-3">{o.side}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">{o.volume_lots}</td>
                        <td className="py-1 pr-3">
                          <OrderStatusBadge status={o.status} />
                        </td>
                        <td className="py-1 font-mono-num text-[#9AA7B4]">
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
                  <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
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
                      <tr key={ev.event_id} className="border-b border-[#1D2633]">
                        <td className="py-1 pr-3 font-mono-num text-[#9AA7B4]">
                          {formatUtcShort(ev.scheduled_time_utc)}
                        </td>
                        <td className="py-1 pr-3 font-semibold text-[#E6EDF3]">{ev.currency}</td>
                        <td className="py-1 pr-3">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${impactBadgeClass(ev.impact)}`}
                          >
                            {ev.impact}
                          </span>
                        </td>
                        <td className="py-1 pr-3 text-[#E6EDF3]">{ev.title}</td>
                        <td className="py-1 pr-3 text-[#9AA7B4]">{ev.category}</td>
                        <td className="py-1 pr-3 font-mono-num text-[#9AA7B4]">
                          {ev.blackout_start_utc && ev.blackout_end_utc
                            ? `${formatUtcTime(ev.blackout_start_utc)}–${formatUtcTime(ev.blackout_end_utc)}`
                            : '—'}
                        </td>
                        <td className="py-1 pr-3 text-right font-mono-num text-[#9AA7B4]">
                          {ev.forecast ?? '—'}
                        </td>
                        <td className="py-1 pr-3 text-right font-mono-num text-[#9AA7B4]">
                          {ev.previous ?? '—'}
                        </td>
                        <td className="py-1 text-right font-mono-num text-[#E6EDF3]">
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
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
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
                      <tr key={v.decision_id} className="border-b border-[#1D2633]">
                        <td className="py-1 pr-3 font-mono-num text-[#9AA7B4]">
                          {formatUtcShort(v.decided_at_utc)}
                        </td>
                        <td className="py-1 pr-3 font-medium">{v.symbol}</td>
                        <td className="py-1 pr-3">{v.side}</td>
                        <td
                          className={`py-1 pr-3 font-semibold ${
                            v.verdict === 'APPROVED' ? 'text-[#26A69A]' : 'text-[#EF5350]'
                          }`}
                        >
                          {v.verdict}
                        </td>
                        <td className="py-1 pr-3 font-mono-num">{v.primary_code ?? '—'}</td>
                        <td className="py-1 pr-3 text-right font-mono-num">
                          {v.approved_lot_size ?? '—'}
                        </td>
                        <td className="py-1 text-right">
                          <Link
                            to={`?inspect=${v.correlation_id}`}
                            className="text-[#58A6FF] hover:underline"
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
