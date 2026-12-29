import { useState } from 'react';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { useMarketPairs, useMarketPrices } from '@/hooks/useDashboardData';
import { compareDecimal, formatPrice } from '@/lib/decimal';
import { useAppStore } from '@/stores/appStore';
import type { Timeframe } from '@/types/domain';

const TIMEFRAMES: Timeframe[] = ['M1', 'M5', 'M15', 'H1', 'H4', 'D1'];

export function MarketsPage() {
  const pairs = useMarketPairs();
  const prices = useMarketPrices();
  const ticks = useAppStore((s) => s.ticks);
  const [selectedSymbol, setSelectedSymbol] = useState('EURUSD');
  const [tf, setTf] = useState<Timeframe>('M15');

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
            <span className="text-xs text-[#9AA7B4]">Completed bars only</span>
          </div>
          <EmptyStateCard
            message="Candlestick & Technical Analysis feed awaiting Phase 2/6 backend"
            detail="TradingView Lightweight Charts will render Bid OHLC, EMA 20/50/200, Bollinger Bands, and S/R zones once /api/v1/market/candles is live."
          />
        </section>
      </div>
    </div>
  );
}
