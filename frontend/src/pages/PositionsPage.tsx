import * as Tabs from '@radix-ui/react-tabs';
import { Download } from 'lucide-react';
import { SideBadge, SignedPnl } from '@/components/MarketBadges';
import { PositionSlTpTrack } from '@/components/positions/PositionSlTpTrack';
import { TradeReportCard } from '@/components/reports';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { OrderStatusBadge } from '@/components/StatusBadge';
import {
  useClosedTrades,
  useOpenPositions,
  useOrders,
  useSessionMe,
  useTradeReports,
} from '@/hooks/useDashboardData';
import { useClosePositionMutation } from '@/hooks/useTradingMutations';
import { formatUtcShort, sanitizeCsvCell, sanitizeCsvHeaderValue } from '@/lib/decimal';
import type { ClosedTrade } from '@/types/domain';

export function PositionsPage() {
  const positions = useOpenPositions();
  const orders = useOrders();
  const history = useClosedTrades();
  const reports = useTradeReports();
  const session = useSessionMe();
  const closePos = useClosePositionMutation();
  const isOperator = session.data?.role === 'operator';

  function exportClosedTradesCsv(items: ClosedTrade[]) {
    const user = sanitizeCsvHeaderValue(session.data?.username ?? 'unknown');
    const nowUtc = new Date().toISOString();
    const headerComment = `# DEMO_DATA — NOT REAL MONEY — exported ${nowUtc} by ${user} — execution_mode=demo`;
    const columns = [
      'data_class',
      'position_id',
      'symbol',
      'side',
      'lots',
      'entry_price',
      'exit_price',
      'gross_pnl',
      'commission',
      'swap',
      'net_pnl',
      'close_reason',
      'opened_at_utc',
      'closed_at_utc',
    ];
    const rows = items.map((t) =>
      [
        'DEMO_DATA',
        t.position_id,
        t.symbol,
        t.side,
        t.lots,
        t.entry_price,
        t.exit_price,
        t.gross_pnl,
        t.commission,
        t.swap,
        t.net_pnl,
        t.close_reason,
        t.opened_at_utc,
        t.closed_at_utc,
      ]
        .map((cell) => `"${sanitizeCsvCell(String(cell)).replace(/"/g, '""')}"`)
        .join(','),
    );
    const csv = [headerComment, columns.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `aifx_DEMO_DATA_trades_${nowUtc.slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <h1 className="text-lg font-semibold text-fg-primary">
        Active Positions &amp; Order/Trade History
      </h1>

      <Tabs.Root defaultValue="open" className="space-y-4">
        <Tabs.List className="flex flex-wrap gap-2 border-b border-hairline pb-2">
          <Tabs.Trigger
            value="open"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Open Positions ({positions.data?.length ?? 0})
          </Tabs.Trigger>
          <Tabs.Trigger
            value="orders"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Order Lifecycle (10-State)
          </Tabs.Trigger>
          <Tabs.Trigger
            value="history"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Closed Trades
          </Tabs.Trigger>
          <Tabs.Trigger
            value="reports"
            className="rounded px-3 py-1.5 text-xs font-medium text-fg-secondary transition-colors hover:text-fg-primary data-[state=active]:bg-surface-2 data-[state=active]:text-accent-sky"
          >
            Trade Reports ({reports.data?.items.length ?? 0})
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="open">
          {positions.isLoading || positions.error ? (
            <QueryPanelState
              isLoading={positions.isLoading}
              error={positions.error}
              onRetry={() => void positions.refetch()}
              title="Open Positions"
            />
          ) : positions.data && positions.data.length === 0 ? (
            <EmptyStateCard message="No open demo positions" />
          ) : (
            <div className="divide-y divide-hairline/60 rounded-md border border-hairline bg-surface-1 p-4 text-xs">
              {positions.data?.map((pos) => (
                <div
                  key={pos.position_id}
                  className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-1 last:pb-1"
                >
                  <div className="min-w-[220px] flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-fg-primary">{pos.symbol}</span>
                      <SideBadge side={pos.side} />
                      <span className="font-mono-num text-fg-secondary">{pos.remaining_lot} lots</span>
                    </div>
                    <PositionSlTpTrack position={pos} />
                  </div>
                  <div className="flex items-center gap-3">
                    <SignedPnl value={pos.unrealized_pnl} ccy="USD" />
                    {isOperator && (
                      <button
                        type="button"
                        disabled={closePos.isPending}
                        onClick={() => closePos.mutate(pos.position_id)}
                        className="rounded border border-gov-negative/55 bg-gov-negative/12 px-2.5 py-1 text-[11px] font-medium text-kill-armed-fg hover:bg-kill-bg hover:text-on-kill disabled:opacity-40"
                      >
                        Close Position
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Tabs.Content>

        <Tabs.Content value="orders">
          {orders.isLoading || orders.error ? (
            <QueryPanelState
              isLoading={orders.isLoading}
              error={orders.error}
              onRetry={() => void orders.refetch()}
              title="Order Lifecycle"
            />
          ) : orders.data && orders.data.items.length === 0 ? (
            <EmptyStateCard message="No demo orders recorded yet" />
          ) : (
            <div className="overflow-x-auto rounded-md border border-hairline bg-surface-1 p-3">
              <table className="w-full min-w-[640px] text-left text-xs">
                <thead className="border-b border-hairline text-fg-secondary">
                  <tr>
                    <th className="py-2 pr-3">Client ID</th>
                    <th className="py-2 pr-3">Pair</th>
                    <th className="py-2 pr-3">Side</th>
                    <th className="py-2 pr-3 text-right">Lots</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.data?.items.map((o) => (
                    <tr
                      key={o.order_id}
                      className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                    >
                      <td className="py-2 pr-3 font-mono-num text-fg-primary">{o.client_order_id}</td>
                      <td className="py-2 pr-3 font-medium text-fg-primary">{o.symbol}</td>
                      <td className="py-2 pr-3">
                        <SideBadge side={o.side} />
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                        {o.volume_lots}
                      </td>
                      <td className="py-2 pr-3">
                        <OrderStatusBadge status={o.status} />
                      </td>
                      <td className="py-2 font-mono-num text-fg-secondary">
                        {formatUtcShort(o.updated_at_utc)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>

        <Tabs.Content value="history" className="space-y-3">
          <div className="flex justify-end">
            <button
              type="button"
              disabled={!history.data?.items.length}
              onClick={() => history.data && exportClosedTradesCsv(history.data.items)}
              className="inline-flex items-center gap-1.5 rounded border border-hairline bg-surface-2 px-3 py-1.5 text-xs text-fg-primary hover:border-accent-sky/55 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Export CSV (DEMO_DATA watermark)
            </button>
          </div>
          {history.isLoading || history.error ? (
            <QueryPanelState
              isLoading={history.isLoading}
              error={history.error}
              onRetry={() => void history.refetch()}
              title="Closed Trade History"
            />
          ) : history.data && history.data.items.length === 0 ? (
            <EmptyStateCard message="No closed demo trades yet" />
          ) : history.data && history.data.items.length > 0 ? (
            <div className="overflow-x-auto rounded-md border border-hairline bg-surface-1 p-3">
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead className="border-b border-hairline text-fg-secondary">
                  <tr>
                    <th className="py-2 pr-3">Closed (UTC)</th>
                    <th className="py-2 pr-3">Pair</th>
                    <th className="py-2 pr-3">Side</th>
                    <th className="py-2 pr-3 text-right">Lots</th>
                    <th className="py-2 pr-3 text-right">Entry</th>
                    <th className="py-2 pr-3 text-right">Exit</th>
                    <th className="py-2 pr-3 text-right">Net P&amp;L</th>
                    <th className="py-2">Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {history.data.items.map((t) => (
                    <tr
                      key={t.position_id}
                      className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                    >
                      <td className="py-2 pr-3 font-mono-num text-fg-secondary">
                        {formatUtcShort(t.closed_at_utc)}
                      </td>
                      <td className="py-2 pr-3 font-medium text-fg-primary">{t.symbol}</td>
                      <td className="py-2 pr-3">
                        <SideBadge side={t.side} />
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">{t.lots}</td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                        {t.entry_price}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                        {t.exit_price}
                      </td>
                      <td className="py-2 pr-3 text-right">
                        <SignedPnl value={t.net_pnl} ccy="USD" />
                      </td>
                      <td className="py-2 text-fg-secondary">{t.close_reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </Tabs.Content>

        <Tabs.Content value="reports" className="space-y-3">
          {reports.isLoading || reports.error ? (
            <QueryPanelState
              isLoading={reports.isLoading}
              error={reports.error}
              onRetry={() => void reports.refetch()}
              title="Trade Reports"
            />
          ) : reports.data && reports.data.items.length === 0 ? (
            <EmptyStateCard message="No trade execution reports recorded yet" />
          ) : (
            <div className="space-y-3">
              {reports.data?.items.map((rep) => (
                <TradeReportCard key={rep.report_id} report={rep} />
              ))}
            </div>
          )}
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
