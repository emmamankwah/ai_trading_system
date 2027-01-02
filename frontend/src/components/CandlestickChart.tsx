import { useEffect, useMemo, useRef, useState } from 'react';
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  type IPriceLine,
  type ISeriesApi,
  type UTCTimestamp,
} from 'lightweight-charts';
import { formatPrice, toChartNumber } from '@/lib/decimal';
import {
  computeBollingerSeries,
  computeEmaSeries,
  computeMacdSeries,
  computeRsiSeries,
  timeframeSeconds,
  type CandlePoint,
} from '@/lib/indicators';
import { getThemeDefinition } from '@/lib/themes';
import { useAppStore } from '@/stores/appStore';
import type { Candle, PriceTick, SupportResistanceZoneView, Timeframe } from '@/types/domain';

export interface IndicatorConfig {
  ema20: boolean;
  ema50: boolean;
  ema200: boolean;
  bollinger: boolean;
  volume: boolean;
  srZones: boolean;
  rsi: boolean;
  macd: boolean;
}

interface HudBar {
  open: string;
  high: string;
  low: string;
  close: string;
  volume: number;
  deltaPct: string;
  isUp: boolean;
}

interface Props {
  candles: Candle[];
  symbol: string;
  timeframe: Timeframe;
  priceDigits?: number;
  liveTick?: PriceTick;
  srZones?: SupportResistanceZoneView[];
  indicators: IndicatorConfig;
  height?: number;
}

function toHudBar(
  bar: { open: number; high: number; low: number; close: number; volume?: number },
  digits: number,
): HudBar {
  const diff = bar.close - bar.open;
  const pct = bar.open !== 0 ? (diff / bar.open) * 100 : 0;
  return {
    open: bar.open.toFixed(digits),
    high: bar.high.toFixed(digits),
    low: bar.low.toFixed(digits),
    close: bar.close.toFixed(digits),
    volume: bar.volume ?? 0,
    deltaPct: `${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%`,
    isUp: diff >= 0,
  };
}

/**
 * TradingView Lightweight Charts v5.4 multi-pane Bid OHLC workstation chart.
 * Uses `toChartNumber()` strictly for canvas geometry — never displayed risk/ledger math.
 */
export function CandlestickChart({
  candles,
  symbol,
  timeframe,
  priceDigits = 5,
  liveTick,
  srZones,
  indicators,
  height,
}: Props) {
  const themeId = useAppStore((s) => s.theme);
  const chartPalette = useMemo(() => getThemeDefinition(themeId).chart, [themeId]);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const bidLineRef = useRef<IPriceLine | null>(null);
  const askLineRef = useRef<IPriceLine | null>(null);
  const lastBarRef = useRef<CandlePoint | null>(null);

  const completedPoints = useMemo<CandlePoint[]>(() => {
    const byTime = new Map<number, CandlePoint>();
    for (const c of candles) {
      if (!c.is_complete) continue;
      const t = Math.floor(Date.parse(c.open_time_utc) / 1000) as UTCTimestamp;
      if (!Number.isFinite(t)) continue;
      byTime.set(t, {
        time: t,
        open: toChartNumber(c.open),
        high: toChartNumber(c.high),
        low: toChartNumber(c.low),
        close: toChartNumber(c.close),
        volume: c.tick_volume,
      });
    }
    return Array.from(byTime.values()).sort((a, b) => a.time - b.time);
  }, [candles]);

  const latestHud = useMemo<HudBar | null>(() => {
    const last = completedPoints[completedPoints.length - 1];
    if (!last) return null;
    return toHudBar(last, priceDigits);
  }, [completedPoints, priceDigits]);

  const [hoveredHud, setHoveredHud] = useState<HudBar | null>(null);
  const hud = hoveredHud ?? latestHud;

  // Build chart & overlays when completed bars, indicator toggles, or active theme change.
  useEffect(() => {
    const el = containerRef.current;
    if (!el || completedPoints.length === 0) return;

    bidLineRef.current = null;
    askLineRef.current = null;

    const minMove = Number((10 ** -priceDigits).toFixed(priceDigits));
    const initialHeight = height ?? Math.max(320, el.clientHeight);
    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: chartPalette.background },
        textColor: chartPalette.textColor,
        fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: chartPalette.gridColor },
        horzLines: { color: chartPalette.gridColor },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: {
          color: chartPalette.crosshairColor,
          labelBackgroundColor: chartPalette.crosshairLabelBg,
        },
        horzLine: {
          color: chartPalette.crosshairColor,
          labelBackgroundColor: chartPalette.crosshairLabelBg,
        },
      },
      width: Math.max(300, el.clientWidth),
      height: initialHeight,
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: chartPalette.borderColor,
        rightOffset: 6,
      },
      rightPriceScale: {
        borderColor: chartPalette.borderColor,
        scaleMargins: {
          top: 0.08,
          bottom: indicators.volume ? 0.22 : 0.08,
        },
      },
    });

    const candleSeries = chart.addSeries(
      CandlestickSeries,
      {
        upColor: chartPalette.upColor,
        downColor: chartPalette.downColor,
        borderVisible: false,
        wickUpColor: chartPalette.upColor,
        wickDownColor: chartPalette.downColor,
        priceFormat: { type: 'price', precision: priceDigits, minMove },
      },
      0,
    );
    candleSeries.setData(
      completedPoints.map(({ time, open, high, low, close }) => ({ time, open, high, low, close })),
    );
    candleSeriesRef.current = candleSeries;
    const latestPoint = completedPoints[completedPoints.length - 1];
    lastBarRef.current = latestPoint ? { ...latestPoint } : null;

    // Optional Tick Volume histogram on Pane 0 bottom band
    if (indicators.volume) {
      const volSeries = chart.addSeries(
        HistogramSeries,
        {
          priceFormat: { type: 'volume' },
          priceScaleId: 'vol',
          lastValueVisible: false,
          priceLineVisible: false,
        },
        0,
      );
      chart.priceScale('vol', 0).applyOptions({
        scaleMargins: { top: 0.82, bottom: 0 },
      });
      volSeries.setData(
        completedPoints.map((p) => ({
          time: p.time,
          value: p.volume,
          color: p.close >= p.open ? chartPalette.volUpColor : chartPalette.volDownColor,
        })),
      );
    }

    // Optional EMAs
    if (indicators.ema20) {
      const s = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.ema20Color,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: true,
          title: 'EMA20',
        },
        0,
      );
      s.setData(computeEmaSeries(completedPoints, 20));
    }
    if (indicators.ema50) {
      const s = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.ema50Color,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: true,
          title: 'EMA50',
        },
        0,
      );
      s.setData(computeEmaSeries(completedPoints, 50));
    }
    if (indicators.ema200) {
      const s = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.ema200Color,
          lineWidth: 2,
          priceLineVisible: false,
          lastValueVisible: true,
          title: 'EMA200',
        },
        0,
      );
      s.setData(computeEmaSeries(completedPoints, 200));
    }

    // Optional Bollinger Bands (20, 2)
    if (indicators.bollinger) {
      const bb = computeBollingerSeries(completedPoints, 20, 2);
      const upper = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.bbOuterColor,
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          priceLineVisible: false,
          lastValueVisible: false,
        },
        0,
      );
      const middle = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.bbMidColor,
          lineWidth: 1,
          lineStyle: LineStyle.Dotted,
          priceLineVisible: false,
          lastValueVisible: false,
        },
        0,
      );
      const lower = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.bbOuterColor,
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          priceLineVisible: false,
          lastValueVisible: false,
        },
        0,
      );
      upper.setData(bb.upper);
      middle.setData(bb.middle);
      lower.setData(bb.lower);
    }

    // Optional S/R Zones dashed price lines
    if (indicators.srZones && srZones && srZones.length > 0) {
      for (const zone of srZones.slice(0, 6)) {
        const mid = (toChartNumber(zone.zone_low) + toChartNumber(zone.zone_high)) / 2;
        const isSupport = zone.zone_type === 'support';
        candleSeries.createPriceLine({
          price: mid,
          color: isSupport ? chartPalette.supportColor : chartPalette.resistanceColor,
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          axisLabelVisible: true,
          title: `${isSupport ? 'S' : 'R'} (${zone.touches}x)`,
        });
      }
    }

    // Optional Synced RSI(14) sub-pane
    let nextPane = 1;
    if (indicators.rsi) {
      const rsiPane = nextPane;
      nextPane += 1;
      const rsiSeries = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.rsiColor,
          lineWidth: 2,
          priceLineVisible: false,
          lastValueVisible: true,
          title: 'RSI(14)',
        },
        rsiPane,
      );
      rsiSeries.setData(computeRsiSeries(completedPoints, 14));
      rsiSeries.createPriceLine({
        price: 70,
        color: chartPalette.rsiOverboughtColor,
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: false,
        title: '70',
      });
      rsiSeries.createPriceLine({
        price: 30,
        color: chartPalette.rsiOversoldColor,
        lineWidth: 1,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: false,
        title: '30',
      });
    }

    // Optional Synced MACD(12,26,9) sub-pane
    if (indicators.macd) {
      const macdPane = nextPane;
      const m = computeMacdSeries(completedPoints, 12, 26, 9, {
        up: chartPalette.macdHistUpColor,
        down: chartPalette.macdHistDownColor,
      });
      const hist = chart.addSeries(
        HistogramSeries,
        { priceLineVisible: false, lastValueVisible: false },
        macdPane,
      );
      const macdLine = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.macdLineColor,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: true,
          title: 'MACD',
        },
        macdPane,
      );
      const sigLine = chart.addSeries(
        LineSeries,
        {
          color: chartPalette.macdSignalColor,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: false,
          title: 'SIG',
        },
        macdPane,
      );
      hist.setData(m.histogram);
      macdLine.setData(m.macd);
      sigLine.setData(m.signal);
    }

    // Stretch factors for crisp main-vs-sub-pane balance
    const panes = chart.panes();
    const p0 = panes[0];
    const p1 = panes[1];
    const p2 = panes[2];
    if (p0 && p1 && p2) {
      p0.setStretchFactor(0.62);
      p1.setStretchFactor(0.19);
      p2.setStretchFactor(0.19);
    } else if (p0 && p1) {
      p0.setStretchFactor(0.75);
      p1.setStretchFactor(0.25);
    }

    // Crosshair OHLC HUD
    const volByTime = new Map<number, number>(completedPoints.map((p) => [p.time, p.volume]));
    chart.subscribeCrosshairMove((param) => {
      if (!param.time) {
        setHoveredHud(null);
        return;
      }
      const data = param.seriesData.get(candleSeries) as
        | { open: number; high: number; low: number; close: number }
        | undefined;
      if (!data) {
        setHoveredHud(null);
        return;
      }
      const vol = typeof param.time === 'number' ? (volByTime.get(param.time) ?? 0) : 0;
      setHoveredHud(toHudBar({ ...data, volume: vol }, priceDigits));
    });

    chart.timeScale().fitContent();

    let ro: ResizeObserver | null = null;
    const updateSize = () => {
      if (containerRef.current) {
        const nextWidth = Math.max(240, containerRef.current.clientWidth);
        if (height === undefined) {
          chart.applyOptions({
            width: nextWidth,
            height: Math.max(320, containerRef.current.clientHeight),
          });
        } else {
          chart.applyOptions({ width: nextWidth });
        }
      }
    };
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(updateSize);
      ro.observe(el);
    }
    window.addEventListener('resize', updateSize);

    return () => {
      window.removeEventListener('resize', updateSize);
      ro?.disconnect();
      candleSeriesRef.current = null;
      bidLineRef.current = null;
      askLineRef.current = null;
      lastBarRef.current = null;
      chart.remove();
    };
  }, [completedPoints, indicators, srZones, priceDigits, height, chartPalette]);

  // Fast-path live MT5 tick updates without recreating the chart
  useEffect(() => {
    const series = candleSeriesRef.current;
    if (!series || !liveTick) return;

    const bid = toChartNumber(liveTick.bid);
    const ask = toChartNumber(liveTick.ask);
    if (!Number.isFinite(bid) || !Number.isFinite(ask) || bid <= 0) return;

    if (bidLineRef.current) {
      bidLineRef.current.applyOptions({ price: bid, color: chartPalette.bidLineColor });
    } else {
      bidLineRef.current = series.createPriceLine({
        price: bid,
        color: chartPalette.bidLineColor,
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        axisLabelVisible: true,
        title: `BID ${formatPrice(liveTick.bid, priceDigits)}`,
      });
    }

    if (askLineRef.current) {
      askLineRef.current.applyOptions({ price: ask, color: chartPalette.askLineColor });
    } else {
      askLineRef.current = series.createPriceLine({
        price: ask,
        color: chartPalette.askLineColor,
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        axisLabelVisible: true,
        title: 'ASK',
      });
    }

    const last = lastBarRef.current;
    if (!last) return;
    const tfSec = timeframeSeconds(timeframe);
    const tickEpoch = Math.floor(Date.parse(liveTick.ts_utc) / 1000);
    if (!Number.isFinite(tickEpoch)) return;
    const bucket = (Math.floor(tickEpoch / tfSec) * tfSec) as UTCTimestamp;

    if (bucket === last.time) {
      const updated: CandlePoint = {
        ...last,
        high: Math.max(last.high, bid),
        low: Math.min(last.low, bid),
        close: bid,
      };
      lastBarRef.current = updated;
      series.update({
        time: updated.time,
        open: updated.open,
        high: updated.high,
        low: updated.low,
        close: updated.close,
      });
    } else if (bucket > last.time) {
      const next: CandlePoint = {
        time: bucket,
        open: bid,
        high: bid,
        low: bid,
        close: bid,
        volume: 1,
      };
      lastBarRef.current = next;
      series.update({
        time: next.time,
        open: next.open,
        high: next.high,
        low: next.low,
        close: next.close,
      });
    }
  }, [liveTick, priceDigits, timeframe, chartPalette]);

  return (
    <div
      className={`relative w-full overflow-hidden bg-canvas ${
        height === undefined ? 'h-full min-h-[340px] flex-1' : ''
      }`}
      style={height !== undefined ? { height } : undefined}
    >
      {/* Top-left floating OHLCV + Indicator Legend HUD */}
      <div className="pointer-events-none absolute top-2 left-2.5 z-10 flex flex-wrap items-center gap-x-3 gap-y-0.5 rounded bg-canvas/85 px-2 py-1 font-mono-num text-[11px] backdrop-blur-xs">
        <span className="font-semibold text-fg-primary">
          {symbol} · {timeframe}
        </span>
        {hud && (
          <>
            <span className="text-fg-secondary">
              O <span className="text-fg-primary">{hud.open}</span>
            </span>
            <span className="text-fg-secondary">
              H <span className="text-fg-primary">{hud.high}</span>
            </span>
            <span className="text-fg-secondary">
              L <span className="text-fg-primary">{hud.low}</span>
            </span>
            <span className="text-fg-secondary">
              C{' '}
              <span className={hud.isUp ? 'text-market-bull' : 'text-market-bear'}>{hud.close}</span>
            </span>
            <span className={hud.isUp ? 'text-market-bull' : 'text-market-bear'}>{hud.deltaPct}</span>
            {indicators.volume && (
              <span className="text-fg-secondary">
                Vol <span className="text-fg-primary">{hud.volume}</span>
              </span>
            )}
          </>
        )}
        <div className="flex items-center gap-2 text-[11px]">
          {indicators.ema20 && <span className="text-accent-sky">● EMA20</span>}
          {indicators.ema50 && <span className="text-gov-warning">● EMA50</span>}
          {indicators.ema200 && <span className="text-chart-backtest">● EMA200</span>}
          {indicators.bollinger && <span className="text-fg-muted">● BB(20,2)</span>}
          {indicators.rsi && <span className="text-chart-backtest">● RSI(14)</span>}
          {indicators.macd && <span className="text-accent-sky">● MACD</span>}
        </div>
      </div>

      <div
        ref={containerRef}
        role="img"
        aria-label={`${symbol} ${timeframe} Bid candlestick chart with ${completedPoints.length} completed bars`}
        className="h-full w-full"
      />
    </div>
  );
}
