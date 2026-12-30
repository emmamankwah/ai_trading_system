import { describe, expect, it } from 'vitest';
import type { UTCTimestamp } from 'lightweight-charts';
import { formatUtcShort, formatUtcTime, pipDistance, splitFxQuote } from '@/lib/decimal';
import {
  computeBollingerSeries,
  computeEmaSeries,
  computeMacdSeries,
  computeRsiSeries,
  higherTimeframe,
  type CandlePoint,
} from '@/lib/indicators';

function makeCandles(count: number): CandlePoint[] {
  const baseTime = 1767052800; // 2025-12-30T00:00:00Z
  const out: CandlePoint[] = [];
  for (let i = 0; i < count; i += 1) {
    const close = 1.06 + i * 0.0002 + Math.sin(i / 3) * 0.001;
    out.push({
      time: (baseTime + i * 900) as UTCTimestamp,
      open: close - 0.0001,
      high: close + 0.0003,
      low: close - 0.0003,
      close,
      volume: 100 + i,
    });
  }
  return out;
}

describe('FX Quote & Time Formatting Helpers', () => {
  it('splits 5-digit and 3-digit quotes without float rounding', () => {
    expect(splitFxQuote('1.06265', 5)).toEqual({ big: '1.06', pips: '26', pipette: '5' });
    expect(splitFxQuote('157.842', 3)).toEqual({ big: '157.', pips: '84', pipette: '2' });
    expect(splitFxQuote('1.10', 5)).toEqual({ big: '1.10', pips: '00', pipette: '0' });
    expect(splitFxQuote(null, 5)).toBeNull();
  });

  it('computes exact signed pip distance via Big.js', () => {
    expect(pipDistance('1.06405', '1.06263', '0.0001')).toBe('+14.2');
    expect(pipDistance('1.06168', '1.06263', '0.0001')).toBe('-9.5');
    expect(pipDistance('157.942', '157.842', '0.01')).toBe('+10.0');
    expect(pipDistance(null, '1.06', '0.0001')).toBe('—');
  });

  it('formats UTC ISO timestamps cleanly', () => {
    expect(formatUtcShort('2026-12-30T14:25:59+00:00')).toBe('2026-12-30 14:25');
    expect(formatUtcTime('2026-12-30T14:25:59+00:00')).toBe('14:25');
    expect(formatUtcTime('2026-12-30T14:25:59+00:00', true)).toBe('14:25:59');
    expect(formatUtcShort(null)).toBe('—');
  });
});

describe('Technical Indicator Overlay Series', () => {
  const candles = makeCandles(80);

  it('computes EMA series with expected warmup length', () => {
    const ema20 = computeEmaSeries(candles, 20);
    expect(ema20).toHaveLength(61);
    expect(ema20[0]?.time).toBe(candles[19]?.time);
  });

  it('computes Bollinger Bands maintaining upper >= middle >= lower', () => {
    const bb = computeBollingerSeries(candles, 20, 2);
    expect(bb.middle).toHaveLength(61);
    for (let i = 0; i < bb.middle.length; i += 1) {
      const u = bb.upper[i];
      const m = bb.middle[i];
      const l = bb.lower[i];
      expect(u?.value).toBeGreaterThanOrEqual(m?.value ?? Infinity);
      expect(m?.value).toBeGreaterThanOrEqual(l?.value ?? Infinity);
    }
  });

  it('computes Wilder RSI strictly within [0, 100]', () => {
    const rsi = computeRsiSeries(candles, 14);
    expect(rsi.length).toBe(66);
    for (const pt of rsi) {
      expect(pt.value).toBeGreaterThanOrEqual(0);
      expect(pt.value).toBeLessThanOrEqual(100);
    }
  });

  it('computes MACD line, signal line, and histogram', () => {
    const macd = computeMacdSeries(candles, 12, 26, 9);
    expect(macd.macd.length).toBe(55);
    expect(macd.signal.length).toBe(47);
    expect(macd.histogram.length).toBe(47);
  });

  it('maps higher timeframes deterministically', () => {
    expect(higherTimeframe('M15')).toBe('H1');
    expect(higherTimeframe('H1')).toBe('H4');
    expect(higherTimeframe('H4')).toBe('D1');
  });
});
