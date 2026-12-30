import { useState } from 'react';
import { CandlestickChart } from '@/components/CandlestickChart';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import {
  useCalendarEvents,
  useMarketAnalysis,
  useMarketCandles,
  useMarketPairs,
  useMarketPrices,
  useMarketSession,
} from '@/hooks/useDashboardData';
import { compareDecimal, formatPrice } from '@/lib/decimal';
import { useAppStore } from '@/stores/appStore';
import type { Timeframe } from '@/types/domain';

const TIMEFRAMES: Timeframe[] = ['M1', 'M5', 'M15', 'H1', 'H4', 'D1'];

function formatUtcShort(iso: string | null | undefined): string {
  if (!iso) return '—';
  return iso.replace('T', ' ').slice(0, 16);
}

function formatTimeOnly(iso: string | null | undefined): string {
  if (!iso) return '—';
  return iso.slice(11, 16);
}

function impactBadgeClass(impact: string): string {
  const upper = impact.toUpperCase();
  if (upper === 'HIGH') return 'bg-[#F85149]/15 text-[#F85149]';
  if (upper === 'MEDIUM') return 'bg-[#D29922]/15 text-[#D29922]';
  return 'bg-[#2A3444] text-[#9AA7B4]';
}

export function MarketsPage() {
  const pairs = useMarketPairs();
  const prices = useMarketPrices();
  const session = useMarketSession();
  const ticks = useAppStore((s) => s.ticks);
  const [selectedSymbol, setSelectedSymbol] = useState('EURUSD');
  const [tf, setTf] = useState<Timeframe>('M15');
  const candles = useMarketCandles(selectedSymbol, tf);
  const analysis = useMarketAnalysis(selectedSymbol, tf);
  const calendar = useCalendarEvents();

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-[#E6EDF3]">Market Watch &amp; MTF Charting</h1>
        <div className="flex gap-1">
          {TIMEFRAMES.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setTf(item)}
              className={`rounded px-2.5 py-1 text-xs font-medium ${
                tf === item
                  ? 'bg-[#58A6FF] text-[#0B0F14]'
                  : 'border border-[#2A3444] bg-[#121821] text-[#9AA7B4]'
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
          <h2 className="mb-3 text-sm font-semibold text-[#E6EDF3]">Pairs</h2>
          {pairs.isLoading || pairs.error ? (
            <QueryPanelState
              isLoading={pairs.isLoading}
              error={pairs.error}
              onRetry={() => void pairs.refetch()}
              title="Market Pairs & Prices"
            />
          ) : pairs.data && pairs.data.length === 0 ? (
            <EmptyStateCard message="No active pairs configured" />
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-1.5">Pair</th>
                  <th className="py-1.5 text-right">Bid</th>
                  <th className="py-1.5 text-right">Ask</th>
                  <th className="py-1.5 text-right">Sprd</th>
                </tr>
              </thead>
              <tbody>
                {pairs.data?.map((inst) => {
                  const live = ticks[inst.symbol];
                  const snap = prices.data?.find((p) => p.symbol === inst.symbol);
                  const tick = live ?? snap;
                  const dir =
                    live?.prevBid && live.bid
                      ? compareDecimal(live.bid, live.prevBid)
                      : 0;
                  return (
                    <tr
                      key={inst.symbol}
                      onClick={() => setSelectedSymbol(inst.symbol)}
                      className={`cursor-pointer border-b border-[#2A3444]/60 ${
                        selectedSymbol === inst.symbol ? 'bg-[#1A2230]' : ''
                      }`}
                    >
                      <td className="py-2 font-medium text-[#E6EDF3]">{inst.display_symbol}</td>
                      <td className="py-2 text-right font-mono-num">
                        {tick ? `${formatPrice(tick.bid, inst.price_digits)} ${dir > 0 ? '▲' : dir < 0 ? '▼' : ''}` : '—'}
                      </td>
                      <td className="py-2 text-right font-mono-num">
                        {tick ? formatPrice(tick.ask, inst.price_digits) : '—'}
                      </td>
                      <td className="py-2 text-right font-mono-num">
                        {tick ? tick.spread_pips : '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </section>

        <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4 lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">
              {selectedSymbol} · {tf} (Bid OHLC)
            </h2>
            <span className="text-xs text-[#9AA7B4]">
              {analysis.data
                ? analysis.data.status === 'insufficient_data'
                  ? `Insufficient Data (${analysis.data.bars_available}/${analysis.data.bars_required})`
                  : `${analysis.data.bars_available} completed bars`
                : 'Completed bars only'}
            </span>
          </div>
          {candles.isLoading || candles.error ? (
            <QueryPanelState
              isLoading={candles.isLoading}
              error={candles.error}
              onRetry={() => void candles.refetch()}
              title="Market Candles"
            />
          ) : candles.data && candles.data.length === 0 ? (
            <EmptyStateCard
              message="No completed candles ingested yet"
              detail="TradingView Lightweight Charts renders Bid OHLC, EMA 20/50/200, Bollinger Bands, and S/R zones once market bars arrive."
            />
          ) : (
            <CandlestickChart
              candles={candles.data ?? []}
              symbol={selectedSymbol}
              timeframe={tf}
              srZones={analysis.data?.sr_zones}
            />
          )}
        </section>
      </div>

      {analysis.data && analysis.data.status === 'ok' ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#E6EDF3]">
                Technical Analysis ({selectedSymbol} · {tf})
              </h2>
              <span className="rounded bg-[#1A2230] px-2 py-0.5 text-xs font-medium text-[#58A6FF]">
                {analysis.data.market_condition ?? 'unknown'}
              </span>
            </div>
            <div className="mb-3 grid grid-cols-3 gap-2 text-xs">
              <div className="rounded border border-[#2A3444] bg-[#0B0F14] p-2">
                <div className="text-[#9AA7B4]">Trend</div>
                <div className="font-semibold text-[#E6EDF3]">{analysis.data.trend ?? '—'}</div>
              </div>
              <div className="rounded border border-[#2A3444] bg-[#0B0F14] p-2">
                <div className="text-[#9AA7B4]">Strength</div>
                <div className="font-semibold text-[#E6EDF3]">
                  {analysis.data.trend_strength ?? '—'}
                </div>
              </div>
              <div className="rounded border border-[#2A3444] bg-[#0B0F14] p-2">
                <div className="text-[#9AA7B4]">Volatility</div>
                <div className="font-semibold text-[#E6EDF3]">
                  {analysis.data.volatility_class ?? '—'}
                </div>
              </div>
            </div>
            <ul className="space-y-1.5 text-xs">
              {(analysis.data.checklist ?? []).map((item) => (
                <li
                  key={item.key}
                  className="flex items-center justify-between border-b border-[#2A3444]/60 py-1"
                >
                  <span className="text-[#E6EDF3]">{item.label}</span>
                  <span
                    className={
                      item.passed === true
                        ? 'font-semibold text-[#3FB950]'
                        : item.passed === false
                          ? 'font-semibold text-[#F85149]'
                          : 'text-[#9AA7B4]'
                    }
                  >
                    {item.passed === true ? 'PASS' : item.passed === false ? 'FAIL' : 'N/A'}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
            <h2 className="mb-3 text-sm font-semibold text-[#E6EDF3]">
              Support &amp; Resistance Zones
            </h2>
            {!analysis.data.sr_zones || analysis.data.sr_zones.length === 0 ? (
              <EmptyStateCard message="No confirmed S/R zones detected in current window" />
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                  <tr>
                    <th className="py-1.5">Type</th>
                    <th className="py-1.5 text-right">Zone</th>
                    <th className="py-1.5 text-right">Touches</th>
                    <th className="py-1.5 text-right">Strength</th>
                  </tr>
                </thead>
                <tbody>
                  {analysis.data.sr_zones.map((z, idx) => (
                    <tr
                      key={`${z.zone_type}-${z.zone_low}-${idx}`}
                      className="border-b border-[#2A3444]/60"
                    >
                      <td
                        className={`py-1.5 font-semibold uppercase ${
                          z.zone_type === 'support' ? 'text-[#3FB950]' : 'text-[#F85149]'
                        }`}
                      >
                        {z.zone_type}
                      </td>
                      <td className="py-1.5 text-right font-mono-num text-[#E6EDF3]">
                        {z.zone_low} – {z.zone_high}
                      </td>
                      <td className="py-1.5 text-right font-mono-num text-[#9AA7B4]">
                        {z.touches}
                      </td>
                      <td className="py-1.5 text-right font-mono-num text-[#E6EDF3]">
                        {Math.round(z.strength * 100)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </div>
      ) : null}

      <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-[#E6EDF3]">Economic Calendar</h2>
          {session.data?.active_blackout ? (
            <span className="rounded border border-[#D29922]/50 bg-[#D29922]/15 px-2 py-0.5 text-xs font-medium text-[#D29922]">
              Active blackout: {session.data.active_blackout.label} (until{' '}
              {formatTimeOnly(session.data.active_blackout.ends_at_utc)} UTC)
            </span>
          ) : session.data?.next_blackout ? (
            <span className="rounded bg-[#1A2230] px-2 py-0.5 text-xs text-[#9AA7B4]">
              Next blackout: {session.data.next_blackout.label} at{' '}
              {formatUtcShort(session.data.next_blackout.starts_at_utc)} UTC
            </span>
          ) : null}
        </div>
        {calendar.isLoading || calendar.error ? (
          <QueryPanelState
            isLoading={calendar.isLoading}
            error={calendar.error}
            onRetry={() => void calendar.refetch()}
            title="Economic Calendar"
          />
        ) : calendar.data && calendar.data.length === 0 ? (
          <EmptyStateCard message="No economic calendar events loaded yet" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-xs">
              <thead className="border-b border-[#2A3444] text-[#9AA7B4]">
                <tr>
                  <th className="py-1.5 pr-3">Time (UTC)</th>
                  <th className="py-1.5 pr-3">CCY</th>
                  <th className="py-1.5 pr-3">Impact</th>
                  <th className="py-1.5 pr-3">Event</th>
                  <th className="py-1.5 pr-3">Category</th>
                  <th className="py-1.5 pr-3">Blackout Window</th>
                  <th className="py-1.5 pr-3 text-right">Forecast</th>
                  <th className="py-1.5 pr-3 text-right">Previous</th>
                  <th className="py-1.5 text-right">Actual</th>
                </tr>
              </thead>
              <tbody>
                {calendar.data?.map((ev) => (
                  <tr key={ev.event_id} className="border-b border-[#2A3444]/60">
                    <td className="py-1.5 pr-3 font-mono-num text-[#9AA7B4]">
                      {formatUtcShort(ev.scheduled_time_utc)}
                    </td>
                    <td className="py-1.5 pr-3 font-semibold text-[#E6EDF3]">{ev.currency}</td>
                    <td className="py-1.5 pr-3">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${impactBadgeClass(ev.impact)}`}
                      >
                        {ev.impact}
                      </span>
                    </td>
                    <td className="py-1.5 pr-3 text-[#E6EDF3]">{ev.title}</td>
                    <td className="py-1.5 pr-3 text-[#9AA7B4]">{ev.category}</td>
                    <td className="py-1.5 pr-3 font-mono-num text-[#9AA7B4]">
                      {ev.blackout_start_utc && ev.blackout_end_utc
                        ? `${formatTimeOnly(ev.blackout_start_utc)}–${formatTimeOnly(ev.blackout_end_utc)}`
                        : '—'}
                    </td>
                    <td className="py-1.5 pr-3 text-right font-mono-num text-[#9AA7B4]">
                      {ev.forecast ?? '—'}
                    </td>
                    <td className="py-1.5 pr-3 text-right font-mono-num text-[#9AA7B4]">
                      {ev.previous ?? '—'}
                    </td>
                    <td className="py-1.5 text-right font-mono-num text-[#E6EDF3]">
                      {ev.actual ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
