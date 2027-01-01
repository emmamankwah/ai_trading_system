import { describe, expect, it } from 'vitest';
import {
  compareDecimal,
  formatMoney,
  formatPrice,
  isNegativeDecimal,
  isPositiveDecimal,
  toChartNumber,
} from '@/lib/decimal';

describe('decimal formatting and comparison edge cases', () => {
  it('handles null, undefined, empty, and negative values safely', () => {
    expect(formatPrice(null)).toBe('—');
    expect(formatPrice('')).toBe('—');
    expect(formatPrice('1.10809', 5)).toBe('1.10809');
    expect(formatMoney('-84.3', 'USD')).toBe('USD -84.30');
    expect(formatMoney('10084.30', 'USD')).toBe('USD 10,084.30');
    expect(compareDecimal('1.10809', '1.11107')).toBe(-1);
    expect(compareDecimal('50.00', '50')).toBe(0);
    expect(isPositiveDecimal('84.30')).toBe(true);
    expect(isNegativeDecimal('-5.10')).toBe(true);
    expect(toChartNumber('1.10809')).toBeCloseTo(1.10809, 5);
    expect(toChartNumber(undefined)).toBe(0);
  });
});
