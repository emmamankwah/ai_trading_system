import * as Tabs from '@radix-ui/react-tabs';
import { Download } from 'lucide-react';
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
      <h1 className="text-lg font-semibold text-[#E6EDF3]">
        Active Positions &amp; Order/Trade History
      </h1>

      <Tabs.Root defaultValue="open" className="space-y-4">
        <Tabs.List className="flex gap-2 border-b border-[#2A3444] pb-2">
          <Tabs.Trigger
            value="open"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
          >
            Open Positions ({positions.data?.length ?? 0})
          </Tabs.Trigger>
          <Tabs.Trigger
            value="orders"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
          >
            Order Lifecycle (10-State)
          </Tabs.Trigger>
          <Tabs.Trigger
            value="history"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
          >
            Closed Trades
          </Tabs.Trigger>
          <Tabs.Trigger
            value="reports"
            className="rounded px-3 py-1.5 text-xs font-medium text-[#9AA7B4] data-[state=active]:bg-[#1A2230] data-[state=active]:text-[#E6EDF3]"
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
            <div className="rounded-md border border-[#2A3444] bg-[#121821] p-4 text-xs">
              {positions.data?.map((pos) => (
                <div
                  key={pos.position_id}
                  className="flex flex-wrap items-center justify-between gap-2 border-b border-[#2A3444]/60 py-2"
                >
                  <div className="min-w-[200px] flex-1 space-y-1">
                    <span className="font-medium text-[#E6EDF3]">
                      {pos.symbol} {pos.side} ({pos.remaining_lot} lots)
                    </span>
                    <PositionSlTpTrack position={pos} />
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-mono-num font-semibold">{pos.unrealized_pnl}</span>
                    {isOperator && (
                      <button
                        type="button"
                        disabled={closePos.isPending}
                        onClick={() => closePos.mutate(pos.position_id)}
                        className="rounded border border-[#F85149]/50 bg-[#F85149]/10 px-2.5 py-1 text-[11px] font-medium text-[#FF7B72] disabled:opacity-40"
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
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-2">Client ID</th>
                  <th className="py-2">Pair</th>
                  <th className="py-2">Side</th>
                  <th className="py-2 text-right">Lots</th>
                  <th className="py-2">Status</th>
                  <th className="py-2">Updated</th>
                </tr>
              </thead>
              <tbody>
                {orders.data?.items.map((o) => (
                  <tr key={o.order_id} className="border-b border-[#2A3444]/60">
                    <td className="py-2 font-mono-num">{o.client_order_id}</td>
                    <td className="py-2">{o.symbol}</td>
                    <td className="py-2">{o.side}</td>
                    <td className="py-2 text-right font-mono-num">{o.volume_lots}</td>
                    <td className="py-2">
                      <OrderStatusBadge status={o.status} />
                    </td>
                    <td className="py-2 font-mono-num text-[#9AA7B4]">
                      {formatUtcShort(o.updated_at_utc)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Tabs.Content>

        <Tabs.Content value="history" className="space-y-3">
          <div className="flex justify-end">
            <button
              type="button"
              disabled={!history.data?.items.length}
              onClick={() => history.data && exportClosedTradesCsv(history.data.items)}
              className="inline-flex items-center gap-1.5 rounded border border-[#2A3444] bg-[#1A2230] px-3 py-1.5 text-xs text-[#E6EDF3] disabled:opacity-40"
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
            <div className="overflow-x-auto rounded-md border border-[#2A3444] bg-[#121821] p-3">
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                  <tr>
                    <th className="py-1.5 pr-3">Closed (UTC)</th>
                    <th className="py-1.5 pr-3">Pair</th>
                    <th className="py-1.5 pr-3">Side</th>
                    <th className="py-1.5 pr-3 text-right">Lots</th>
                    <th className="py-1.5 pr-3 text-right">Entry</th>
                    <th className="py-1.5 pr-3 text-right">Exit</th>
                    <th className="py-1.5 pr-3 text-right">Net P&amp;L</th>
                    <th className="py-1.5">Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {history.data.items.map((t) => (
                    <tr key={t.position_id} className="border-b border-[#2A3444]/60">
                      <td className="py-1.5 pr-3 font-mono-num text-[#9AA7B4]">
                        {formatUtcShort(t.closed_at_utc)}
                      </td>
                      <td className="py-1.5 pr-3 font-medium text-[#E6EDF3]">{t.symbol}</td>
                      <td className="py-1.5 pr-3">{t.side}</td>
                      <td className="py-1.5 pr-3 text-right font-mono-num">{t.lots}</td>
                      <td className="py-1.5 pr-3 text-right font-mono-num">{t.entry_price}</td>
                      <td className="py-1.5 pr-3 text-right font-mono-num">{t.exit_price}</td>
                      <td className="py-1.5 pr-3 text-right font-mono-num font-semibold">
                        {t.net_pnl}
                      </td>
                      <td className="py-1.5 text-[#9AA7B4]">{t.close_reason}</td>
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
