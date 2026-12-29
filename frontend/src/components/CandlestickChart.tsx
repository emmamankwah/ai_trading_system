import { useEffect, useRef } from 'react';
import { CandlestickSeries, ColorType, createChart, type UTCTimestamp } from 'lightweight-charts';
import { toChartNumber } from '@/lib/decimal';
import type { Candle } from '@/types/domain';

interface Props {
  candles: Candle[];
  symbol: string;
  timeframe: string;
}

/**
 * TradingView Lightweight Charts v5 Bid OHLC candlestick chart (Apache 2.0).
 * Uses `toChartNumber()` strictly for chart geometry, never displayed financial text.
 */
export function CandlestickChart({ candles, symbol, timeframe }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || candles.length === 0) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: '#0B0F14' },
        textColor: '#9AA7B4',
      },
      grid: {
        vertLines: { color: '#1A2230' },
        horzLines: { color: '#1A2230' },
      },
      width: el.clientWidth,
      height: 360,
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: '#2A3444',
      },
      rightPriceScale: {
        borderColor: '#2A3444',
      },
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#3FB950',
      downColor: '#F85149',
      borderVisible: false,
      wickUpColor: '#3FB950',
      wickDownColor: '#F85149',
    });

    const data = candles
      .filter((c) => c.is_complete)
      .map((c) => ({
        time: Math.floor(Date.parse(c.open_time_utc) / 1000) as UTCTimestamp,
        open: toChartNumber(c.open),
        high: toChartNumber(c.high),
        low: toChartNumber(c.low),
        close: toChartNumber(c.close),
      }));

    series.setData(data);
    chart.timeScale().fitContent();

    const onResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener('resize', onResize);

    return () => {
      window.removeEventListener('resize', onResize);
      chart.remove();
    };
  }, [candles]);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label={`${symbol} ${timeframe} Bid candlestick chart with ${candles.length} completed bars`}
      className="h-[360px] w-full overflow-hidden rounded border border-[#2A3444]"
    />
  );
}
