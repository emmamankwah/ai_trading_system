import type { UTCTimestamp } from 'lightweight-charts';
import type { Timeframe } from '@/types/domain';

export interface CandlePoint {
  time: UTCTimestamp;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface TimeValuePoint {
  time: UTCTimestamp;
  value: number;
}

export interface HistogramPoint {
  time: UTCTimestamp;
  value: number;
  color: string;
}

export function timeframeSeconds(tf: Timeframe): number {
  switch (tf) {
    case 'M1':
      return 60;
    case 'M5':
      return 300;
    case 'M15':
      return 900;
    case 'H1':
      return 3600;
    case 'H4':
      return 14400;
    case 'D1':
      return 86400;
  }
}

export function higherTimeframe(tf: Timeframe): Timeframe {
  switch (tf) {
    case 'M1':
      return 'M15';
    case 'M5':
      return 'H1';
    case 'M15':
      return 'H1';
    case 'H1':
      return 'H4';
    case 'H4':
      return 'D1';
    case 'D1':
      return 'H4';
  }
}

/**
 * Exponential Moving Average matching `pandas.Series.ewm(span=period, adjust=False, min_periods=period)`.
 * Strictly for chart geometry overlays — never used for displayed financial arithmetic or risk logic.
 */
export function computeEmaSeries(candles: CandlePoint[], period: number): TimeValuePoint[] {
  const first = candles[0];
  if (!first || period <= 0 || candles.length < period) return [];
  const alpha = 2 / (period + 1);
  let ema = first.close;
  const out: TimeValuePoint[] = [];
  for (let i = 0; i < candles.length; i += 1) {
    const bar = candles[i];
    if (!bar) continue;
    if (i > 0) {
      ema = alpha * bar.close + (1 - alpha) * ema;
    }
    if (i >= period - 1) {
      out.push({ time: bar.time, value: ema });
    }
  }
  return out;
}

/**
 * Bollinger Bands with population std dev (`ddof=0`) matching `app/analysis/indicators.py`.
 */
export function computeBollingerSeries(
  candles: CandlePoint[],
  period = 20,
  stdDev = 2,
): { upper: TimeValuePoint[]; middle: TimeValuePoint[]; lower: TimeValuePoint[] } {
  const upper: TimeValuePoint[] = [];
  const middle: TimeValuePoint[] = [];
  const lower: TimeValuePoint[] = [];
  if (period <= 0 || candles.length < period) {
    return { upper, middle, lower };
  }
  for (let i = period - 1; i < candles.length; i += 1) {
    const bar = candles[i];
    if (!bar) continue;
    let sum = 0;
    for (let j = i - period + 1; j <= i; j += 1) {
      sum += candles[j]?.close ?? 0;
    }
    const mean = sum / period;
    let sqSum = 0;
    for (let j = i - period + 1; j <= i; j += 1) {
      const d = (candles[j]?.close ?? mean) - mean;
      sqSum += d * d;
    }
    const sd = Math.sqrt(sqSum / period);
    const t = bar.time;
    middle.push({ time: t, value: mean });
    upper.push({ time: t, value: mean + stdDev * sd });
    lower.push({ time: t, value: mean - stdDev * sd });
  }
  return { upper, middle, lower };
}

/**
 * Wilder RSI matching `app/analysis/indicators.py`.
 */
export function computeRsiSeries(candles: CandlePoint[], period = 14): TimeValuePoint[] {
  if (period <= 0 || candles.length <= period) return [];
  const alpha = 1 / period;
  let avgGain = 0;
  let avgLoss = 0;
  let seeded = false;
  const out: TimeValuePoint[] = [];

  for (let i = 1; i < candles.length; i += 1) {
    const cur = candles[i];
    const prev = candles[i - 1];
    if (!cur || !prev) continue;
    const delta = cur.close - prev.close;
    const gain = delta > 0 ? delta : 0;
    const loss = delta < 0 ? -delta : 0;
    if (!seeded) {
      avgGain = gain;
      avgLoss = loss;
      seeded = true;
    } else {
      avgGain = alpha * gain + (1 - alpha) * avgGain;
      avgLoss = alpha * loss + (1 - alpha) * avgLoss;
    }
    if (i >= period) {
      let value: number;
      if (avgGain === 0 && avgLoss === 0) {
        value = 50;
      } else if (avgLoss === 0) {
        value = 100;
      } else if (avgGain === 0) {
        value = 0;
      } else {
        const rs = avgGain / avgLoss;
        value = 100 - 100 / (1 + rs);
      }
      out.push({ time: cur.time, value });
    }
  }
  return out;
}

/**
 * MACD (12, 26, 9) matching `app/analysis/indicators.py`.
 */
export function computeMacdSeries(
  candles: CandlePoint[],
  fast = 12,
  slow = 26,
  signalPeriod = 9,
  histColors?: { up: string; down: string },
): { macd: TimeValuePoint[]; signal: TimeValuePoint[]; histogram: HistogramPoint[] } {
  const macdLine: TimeValuePoint[] = [];
  const signalLine: TimeValuePoint[] = [];
  const histogram: HistogramPoint[] = [];
  const first = candles[0];
  if (!first || fast >= slow || candles.length < slow) {
    return { macd: macdLine, signal: signalLine, histogram };
  }

  const alphaFast = 2 / (fast + 1);
  const alphaSlow = 2 / (slow + 1);
  const alphaSig = 2 / (signalPeriod + 1);

  let emaFast = first.close;
  let emaSlow = first.close;
  let sig = 0;
  let sigCount = 0;

  for (let i = 0; i < candles.length; i += 1) {
    const bar = candles[i];
    if (!bar) continue;
    const close = bar.close;
    if (i > 0) {
      emaFast = alphaFast * close + (1 - alphaFast) * emaFast;
      emaSlow = alphaSlow * close + (1 - alphaSlow) * emaSlow;
    }
    if (i >= slow - 1) {
      const m = emaFast - emaSlow;
      macdLine.push({ time: bar.time, value: m });
      if (sigCount === 0) {
        sig = m;
      } else {
        sig = alphaSig * m + (1 - alphaSig) * sig;
      }
      sigCount += 1;
      if (sigCount >= signalPeriod) {
        const h = m - sig;
        signalLine.push({ time: bar.time, value: sig });
        histogram.push({
          time: bar.time,
          value: h,
          color:
            h >= 0
              ? (histColors?.up ?? 'rgba(38, 166, 154, 0.7)')
              : (histColors?.down ?? 'rgba(239, 83, 80, 0.7)'),
        });
      }
    }
  }
  return { macd: macdLine, signal: signalLine, histogram };
}
