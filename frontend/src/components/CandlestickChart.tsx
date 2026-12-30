import { useEffect, useRef } from 'react';
import {
  CandlestickSeries,
  ColorType,
  LineStyle,
  createChart,
  type UTCTimestamp,
} from 'lightweight-charts';
import { toChartNumber } from '@/lib/decimal';
import type { Candle, SupportResistanceZoneView } from '@/types/domain';

interface Props {
  candles: Candle[];
  symbol: string;
  timeframe: string;
  srZones?: SupportResistanceZoneView[];
}

/**
 * TradingView Lightweight Charts v5 Bid OHLC candlestick chart (Apache 2.0).
 * Uses `toChartNumber()` strictly for chart geometry, never displayed financial text.
 */
export function CandlestickChart({ candles, symbol, timeframe, srZones }: Props) {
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

    // Subtle S/R dashed price lines (top support & resistance zones)
    if (srZones && srZones.length > 0) {
      for (const zone of srZones.slice(0, 6)) {
        const mid = (toChartNumber(zone.zone_low) + toChartNumber(zone.zone_high)) / 2;
        const isSupport = zone.zone_type === 'support';
        series.createPriceLine({
          price: mid,
          color: isSupport ? 'rgba(63, 185, 80, 0.7)' : 'rgba(248, 81, 73, 0.7)',
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          axisLabelVisible: true,
          title: `${isSupport ? 'S' : 'R'} (${zone.touches}x)`,
        });
      }
    }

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
  }, [candles, srZones]);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label={`${symbol} ${timeframe} Bid candlestick chart with ${candles.length} completed bars`}
      className="h-[360px] w-full overflow-hidden rounded border border-[#2A3444]"
    />
  );
}
