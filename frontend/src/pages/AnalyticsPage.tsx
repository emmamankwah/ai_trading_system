import { useMemo } from 'react';
import Big from 'big.js';
import { SignedPnl } from '@/components/MarketBadges';
import { TradeReportCard } from '@/components/reports';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { useClosedTrades, useLatestTradeReport } from '@/hooks/useDashboardData';
import { formatMoney, formatUtcShort, toChartNumber } from '@/lib/decimal';
import type { ClosedTrade } from '@/types/domain';

interface EquityPoint {
  index: number;
  label: string;
  equity: number;
  drawdown: number;
}

interface PairStats {
  symbol: string;
  count: number;
  winRatePct: string;
  grossPnl: string;
  costs: string;
  netPnl: string;
}

function safeBig(value: string | null | undefined): Big {
  if (!value) return new Big(0);
  try {
    return new Big(value);
  } catch {
    return new Big(0);
  }
}

function computeAnalytics(trades: ClosedTrade[]) {
  const sorted = [...trades].sort((a, b) => a.closed_at_utc.localeCompare(b.closed_at_utc));
  let netTotal = new Big(0);
  let grossProfit = new Big(0);
  let grossLossAbs = new Big(0);
  let wins = 0;
  let peak = new Big(0);
  let maxDd = new Big(0);

  const curve: EquityPoint[] = [];
  const byPair = new Map<
    string,
    { count: number; wins: number; gross: Big; costs: Big; net: Big }
  >();

  sorted.forEach((t, idx) => {
    const net = safeBig(t.net_pnl);
    const gross = safeBig(t.gross_pnl);
    const cost = safeBig(t.commission).plus(safeBig(t.swap));

    netTotal = netTotal.plus(net);
    if (net.gt(0)) {
      wins += 1;
      grossProfit = grossProfit.plus(net);
    } else if (net.lt(0)) {
      grossLossAbs = grossLossAbs.plus(net.abs());
    }

    if (netTotal.gt(peak)) {
      peak = netTotal;
    }
    const dd = peak.minus(netTotal);
    if (dd.gt(maxDd)) {
      maxDd = dd;
    }

    curve.push({
      index: idx + 1,
      label: formatUtcShort(t.closed_at_utc),
      equity: toChartNumber(netTotal.toFixed(2)),
      drawdown: toChartNumber(dd.times(-1).toFixed(2)),
    });

    const cur = byPair.get(t.symbol) ?? {
      count: 0,
      wins: 0,
      gross: new Big(0),
      costs: new Big(0),
      net: new Big(0),
    };
    cur.count += 1;
    if (net.gt(0)) cur.wins += 1;
    cur.gross = cur.gross.plus(gross);
    cur.costs = cur.costs.plus(cost);
    cur.net = cur.net.plus(net);
    byPair.set(t.symbol, cur);
  });

  const count = sorted.length;
  const winRatePct = count > 0 ? new Big(wins).div(count).times(100).toFixed(1) : null;
  const expectancy = count > 0 ? netTotal.div(count).toFixed(2) : null;
  const profitFactor =
    count === 0
      ? null
      : grossLossAbs.gt(0)
        ? grossProfit.div(grossLossAbs).toFixed(2)
        : grossProfit.gt(0)
          ? '∞'
          : '0.00';

  const pairStats: PairStats[] = Array.from(byPair.entries())
    .map(([symbol, s]) => ({
      symbol,
      count: s.count,
      winRatePct: new Big(s.wins).div(s.count).times(100).toFixed(1),
      grossPnl: s.gross.toFixed(2),
      costs: s.costs.toFixed(2),
      netPnl: s.net.toFixed(2),
    }))
    .sort((a, b) => safeBig(b.netPnl).cmp(safeBig(a.netPnl)));

  return {
    count,
    wins,
    netTotal: netTotal.toFixed(2),
    maxDd: maxDd.toFixed(2),
    winRatePct,
    expectancy,
    profitFactor,
    curve,
    pairStats,
  };
}

function EquityDrawdownChart({ curve }: { curve: EquityPoint[] }) {
  const width = 640;
  const height = 220;
  const padX = 48;
  const eqTop = 18;
  const eqBottom = 132;
  const ddTop = 154;
  const ddBottom = 202;

  const eqValues = [0, ...curve.map((p) => p.equity)];
  const eqMin = Math.min(...eqValues);
  const eqMax = Math.max(...eqValues);
  const eqSpan = eqMax - eqMin || 1;

  const ddValues = [0, ...curve.map((p) => p.drawdown)];
  const ddMin = Math.min(...ddValues);
  const ddSpan = Math.abs(ddMin) || 1;

  const xAt = (idx: number) =>
    curve.length <= 1
      ? padX
      : padX + (idx / (curve.length - 1)) * (width - padX - 18);

  const yEq = (val: number) => eqBottom - ((val - eqMin) / eqSpan) * (eqBottom - eqTop);
  const yDd = (val: number) => ddTop + (Math.abs(val) / ddSpan) * (ddBottom - ddTop);

  const eqLinePoints = curve.map((p, idx) => `${xAt(idx).toFixed(1)},${yEq(p.equity).toFixed(1)}`).join(' ');
  const ddAreaPoints = [
    `${xAt(0).toFixed(1)},${ddTop}`,
    ...curve.map((p, idx) => `${xAt(idx).toFixed(1)},${yDd(p.drawdown).toFixed(1)}`),
    `${xAt(curve.length - 1).toFixed(1)},${ddTop}`,
  ].join(' ');
  const zeroY = yEq(0);

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={`Cumulative post-cost equity and drawdown curve across ${curve.length} closed demo trades`}
      className="h-56 w-full"
    >
      {/* Equity pane grid & zero baseline */}
      <line x1={padX} y1={eqTop} x2={width - 18} y2={eqTop} stroke="var(--theme-surface-2)" strokeWidth="1" />
      <line x1={padX} y1={eqBottom} x2={width - 18} y2={eqBottom} stroke="var(--theme-border)" strokeWidth="1" />
      <line
        x1={padX}
        y1={zeroY}
        x2={width - 18}
        y2={zeroY}
        stroke="var(--theme-text-muted)"
        strokeWidth="1"
        strokeDasharray="4 4"
        strokeOpacity="0.6"
      />
      <text
        x={padX - 6}
        y={eqTop + 4}
        textAnchor="end"
        fill="var(--theme-text-muted)"
        fontSize="10"
        className="font-mono-num"
      >
        {eqMax.toFixed(0)}
      </text>
      <text
        x={padX - 6}
        y={eqBottom + 3}
        textAnchor="end"
        fill="var(--theme-text-muted)"
        fontSize="10"
        className="font-mono-num"
      >
        {eqMin.toFixed(0)}
      </text>
      <polyline
        fill="none"
        stroke="var(--theme-accent-sky)"
        strokeWidth="2"
        strokeLinejoin="round"
        strokeLinecap="round"
        points={eqLinePoints}
      />

      {/* Drawdown pane */}
      <line x1={padX} y1={ddTop} x2={width - 18} y2={ddTop} stroke="var(--theme-border)" strokeWidth="1" />
      <polygon points={ddAreaPoints} fill="var(--theme-market-bear)" fillOpacity="0.22" />
      <polyline
        fill="none"
        stroke="var(--theme-market-bear)"
        strokeWidth="1.5"
        points={curve.map((p, idx) => `${xAt(idx).toFixed(1)},${yDd(p.drawdown).toFixed(1)}`).join(' ')}
      />
      <text
        x={padX - 6}
        y={ddTop + 4}
        textAnchor="end"
        fill="var(--theme-text-muted)"
        fontSize="10"
        className="font-mono-num"
      >
        0
      </text>
      <text
        x={padX - 6}
        y={ddBottom + 3}
        textAnchor="end"
        fill="var(--theme-market-bear)"
        fontSize="10"
        className="font-mono-num"
      >
        {ddMin.toFixed(0)}
      </text>
      <text x={padX} y={height - 4} fill="var(--theme-text-muted)" fontSize="10">
        {curve[0]?.label ?? ''}
      </text>
      <text x={width - 18} y={height - 4} textAnchor="end" fill="var(--theme-text-muted)" fontSize="10">
        {curve[curve.length - 1]?.label ?? ''}
      </text>
    </svg>
  );
}

export function AnalyticsPage() {
  const history = useClosedTrades();
  const latestReport = useLatestTradeReport();
  const trades = useMemo(() => history.data?.items ?? [], [history.data?.items]);
  const hasTrades = Boolean(trades.length > 0 || latestReport.data);
  const stats = useMemo(() => computeAnalytics(trades), [trades]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-fg-primary">
          Performance &amp; Backtest Comparison
        </h1>
        {trades.length > 0 && (
          <span className="font-mono-num text-xs text-fg-secondary">
            {trades.length} closed demo trade{trades.length === 1 ? '' : 's'}
          </span>
        )}
      </div>

      {history.isLoading || history.error ? (
        <QueryPanelState
          isLoading={history.isLoading}
          error={history.error}
          onRetry={() => void history.refetch()}
          title="Performance Analytics"
        />
      ) : !hasTrades ? (
        <EmptyStateCard
          message="No closed demo trades yet. Performance metrics appear after the first closed trade."
          detail="Nothing on this page is estimated or simulated. Equity curves and ML quality cards remain hidden until at least 1 closed demo trade exists."
        />
      ) : (
        <div className="space-y-5">
          {/* Post-Cost Performance KPI Row */}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <MetricCard
              label="Net Return (Post-Cost)"
              node={
                stats.count > 0 ? (
                  <SignedPnl value={stats.netTotal} ccy="USD" className="text-lg" />
                ) : (
                  <span className="font-mono-num text-lg text-fg-muted">—</span>
                )
              }
            />
            <MetricCard label="Profit Factor" value={stats.profitFactor ?? '—'} />
            <MetricCard
              label="Win Rate"
              value={stats.winRatePct ? `${stats.winRatePct}%` : '—'}
              helper={stats.count > 0 ? `${stats.wins} / ${stats.count} winning` : undefined}
            />
            <MetricCard
              label="Max Drawdown"
              value={stats.count > 0 ? formatMoney(stats.maxDd, 'USD') : '—'}
              valueTone={stats.count > 0 && safeBig(stats.maxDd).gt(0) ? 'text-market-bear' : 'text-fg-primary'}
            />
            <MetricCard
              label="Expectancy / Trade"
              node={
                stats.expectancy !== null ? (
                  <SignedPnl value={stats.expectancy} ccy="USD" className="text-lg" />
                ) : (
                  <span className="font-mono-num text-lg text-fg-muted">—</span>
                )
              }
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            {/* Equity & Underwater Drawdown Curve */}
            <section className="rounded-md border border-hairline bg-surface-1 p-4 lg:col-span-2">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-fg-primary">
                  Trading Profitability (Post-Cost)
                </h2>
                <div className="flex items-center gap-3 text-[11px] text-fg-secondary">
                  <span className="inline-flex items-center gap-1">
                    <span className="h-2 w-2 rounded-full bg-accent-sky" aria-hidden="true" />
                    Cumulative Net P&amp;L
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <span className="h-2 w-2 rounded-full bg-market-bear" aria-hidden="true" />
                    Drawdown
                  </span>
                </div>
              </div>
              {stats.curve.length >= 2 ? (
                <EquityDrawdownChart curve={stats.curve} />
              ) : (
                <div className="flex h-44 items-center justify-center rounded border border-dashed border-hairline bg-canvas px-4 text-center text-xs text-fg-secondary">
                  {stats.curve.length === 1
                    ? '1 closed demo trade recorded. At least 2 closed trades are required to render an equity curve.'
                    : 'No closed trade history returned yet. Equity curve populates automatically once trades close.'}
                </div>
              )}
            </section>

            {/* ML Prediction Quality (strictly separate from trading profitability) */}
            <section className="flex flex-col justify-between rounded-md border border-hairline bg-surface-1 p-4">
              <div>
                <h2 className="text-sm font-semibold text-fg-primary">
                  ML Prediction Quality (Separate — Not Profit)
                </h2>
                <p className="mt-1 text-xs text-fg-secondary">
                  Prediction accuracy ≠ trading profitability.
                </p>
                {latestReport.data?.ai_trace.ml_prediction ? (
                  <div className="mt-4 rounded border border-accent-sky/40 bg-canvas p-3 text-xs">
                    <p className="font-mono-num font-semibold text-accent-sky">
                      Latest ML: {latestReport.data.ai_trace.ml_prediction.predicted_class} (conf{' '}
                      {latestReport.data.ai_trace.ml_prediction.confidence})
                    </p>
                    <p className="mt-1 text-[11px] text-fg-secondary">
                      Model: {latestReport.data.ai_trace.ml_prediction.model_name}{' '}
                      {latestReport.data.ai_trace.ml_prediction.model_version}
                    </p>
                  </div>
                ) : (
                  <p className="mt-4 text-xs text-fg-muted">
                    No ML prediction attached to the latest report.
                  </p>
                )}
              </div>
              <p className="mt-4 border-t border-hairline pt-3 text-[11px] text-fg-muted">
                All profitability figures above are computed strictly from closed demo trades after
                commission and swap.
              </p>
            </section>
          </div>

          {/* Per-Pair Attribution Table */}
          {stats.pairStats.length > 0 && (
            <section className="overflow-x-auto rounded-md border border-hairline bg-surface-1 p-4">
              <h2 className="mb-3 text-sm font-semibold text-fg-primary">Per-Pair Attribution</h2>
              <table className="w-full min-w-[580px] text-left text-xs">
                <thead className="border-b border-hairline text-fg-secondary">
                  <tr>
                    <th className="py-2 pr-3">Pair</th>
                    <th className="py-2 pr-3 text-right">Trades</th>
                    <th className="py-2 pr-3 text-right">Win Rate</th>
                    <th className="py-2 pr-3 text-right">Gross P&amp;L</th>
                    <th className="py-2 pr-3 text-right">Costs</th>
                    <th className="py-2 text-right">Net P&amp;L</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.pairStats.map((row) => (
                    <tr
                      key={row.symbol}
                      className="border-b border-hairline/60 transition-colors hover:bg-surface-2/50"
                    >
                      <td className="py-2 pr-3 font-medium text-fg-primary">{row.symbol}</td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                        {row.count}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-secondary">
                        {row.winRatePct}%
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-primary">
                        {formatMoney(row.grossPnl, 'USD')}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono-num text-fg-secondary">
                        {formatMoney(row.costs, 'USD')}
                      </td>
                      <td className="py-2 text-right">
                        <SignedPnl value={row.netPnl} ccy="USD" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          )}

          {latestReport.data && (
            <section className="space-y-2">
              <h2 className="text-sm font-semibold text-fg-primary">Latest Demo Trade Report</h2>
              <TradeReportCard report={latestReport.data} />
            </section>
          )}
        </div>
      )}
    </div>
  );
}

function MetricCard({
  label,
  value,
  node,
  helper,
  valueTone = 'text-fg-primary',
}: {
  label: string;
  value?: string;
  node?: React.ReactNode;
  helper?: string;
  valueTone?: string;
}) {
  return (
    <div className="rounded-md border border-hairline bg-surface-1 p-3.5">
      <div className="text-[11px] font-medium text-fg-secondary">{label}</div>
      <div className={`mt-1 font-mono-num text-lg font-semibold ${valueTone}`}>
        {node ?? value}
      </div>
      {helper && <div className="mt-0.5 text-[11px] text-fg-muted">{helper}</div>}
    </div>
  );
}
