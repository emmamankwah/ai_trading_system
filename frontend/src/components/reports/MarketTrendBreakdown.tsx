import type { TradeMarketContext } from '@/types/domain';

interface Props {
  context: TradeMarketContext;
}

export function MarketTrendBreakdown({ context }: Props) {
  return (
    <section className="space-y-3 rounded-md border border-hairline bg-canvas p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-fg-primary">
          Market Trend &amp; Indicators ({context.symbol} {context.timeframe})
        </h3>
        <span className="rounded border border-market-bull/45 bg-market-bull/14 px-2 py-0.5 text-[11px] font-semibold uppercase text-market-bull">
          {context.trend ?? 'neutral'} ({context.trend_strength ?? 'n/a'})
        </span>
      </div>

      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div>
          <dt className="text-[11px] text-fg-secondary">EMA 20 / 50 / 200</dt>
          <dd className="font-mono-num text-fg-primary">
            {context.ema_20 ?? '—'} / {context.ema_50 ?? '—'} / {context.ema_200 ?? '—'}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">RSI (14)</dt>
          <dd className="font-mono-num text-fg-primary">{context.rsi_14 ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">MACD Hist</dt>
          <dd className="font-mono-num text-fg-primary">{context.macd_histogram ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-[11px] text-fg-secondary">ATR (14) / Volatility</dt>
          <dd className="font-mono-num text-fg-primary">
            {context.atr_14 ?? '—'} ({context.volatility_class ?? '—'})
          </dd>
        </div>
      </dl>

      {context.checklist.length > 0 && (
        <ul className="grid gap-1 sm:grid-cols-2">
          {context.checklist.map((item) => (
            <li key={item.key} className="flex items-center justify-between text-[11px]">
              <span className="text-fg-secondary">{item.label}</span>
              <span className={item.passed ? 'text-gov-positive' : 'text-gov-negative'}>
                {item.passed ? 'PASS' : 'FAIL'}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
