import type { TradeMarketContext } from '@/types/domain';

interface Props {
  context: TradeMarketContext;
}

export function MarketTrendBreakdown({ context }: Props) {
  return (
    <section className="space-y-3 rounded-md border border-[#2A3444] bg-[#0B0F14] p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-[#E6EDF3]">
          Market Trend &amp; Indicators ({context.symbol} {context.timeframe})
        </h3>
        <span className="rounded border border-[#2EA043]/40 bg-[#2EA043]/10 px-2 py-0.5 text-[10px] font-semibold uppercase text-[#56D364]">
          {context.trend ?? 'neutral'} ({context.trend_strength ?? 'n/a'})
        </span>
      </div>

      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">EMA 20 / 50 / 200</dt>
          <dd className="font-mono-num text-[#E6EDF3]">
            {context.ema_20 ?? '—'} / {context.ema_50 ?? '—'} / {context.ema_200 ?? '—'}
          </dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">RSI (14)</dt>
          <dd className="font-mono-num text-[#E6EDF3]">{context.rsi_14 ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">MACD Hist</dt>
          <dd className="font-mono-num text-[#E6EDF3]">{context.macd_histogram ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-[10px] text-[#9AA7B4]">ATR (14) / Volatility</dt>
          <dd className="font-mono-num text-[#E6EDF3]">
            {context.atr_14 ?? '—'} ({context.volatility_class ?? '—'})
          </dd>
        </div>
      </dl>

      {context.checklist.length > 0 && (
        <ul className="grid gap-1 sm:grid-cols-2">
          {context.checklist.map((item) => (
            <li key={item.key} className="flex items-center justify-between text-[11px]">
              <span className="text-[#9AA7B4]">{item.label}</span>
              <span className={item.passed ? 'text-[#56D364]' : 'text-[#F85149]'}>
                {item.passed ? 'PASS' : 'FAIL'}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
