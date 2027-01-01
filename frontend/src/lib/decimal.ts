import Big from 'big.js';
import type { DecimalString } from '@/types/domain';

/**
 * Format a DecimalString to fixed decimal places purely via string manipulation
 * (no float conversion). Pads trailing zeros or truncates without float rounding.
 */
export function formatPrice(value: DecimalString | null | undefined, digits = 5): string {
  if (value === null || value === undefined || value === '') {
    return '—';
  }
  const trimmed = value.trim();
  const sign = trimmed.startsWith('-') ? '-' : '';
  const unsigned = sign ? trimmed.slice(1) : trimmed;
  const [intPart = '0', fracPart = ''] = unsigned.split('.');
  if (digits <= 0) {
    return `${sign}${intPart}`;
  }
  const paddedFrac = fracPart.padEnd(digits, '0').slice(0, digits);
  return `${sign}${intPart}.${paddedFrac}`;
}

/**
 * Format monetary DecimalString with thousands separators on the integer part.
 */
export function formatMoney(
  value: DecimalString | null | undefined,
  ccy?: string,
  decimals = 2,
): string {
  if (value === null || value === undefined || value === '') {
    return '—';
  }
  const trimmed = value.trim();
  const sign = trimmed.startsWith('-') ? '-' : '';
  const unsigned = sign ? trimmed.slice(1) : trimmed;
  const [intPart = '0', fracPart = ''] = unsigned.split('.');
  const groupedInt = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const paddedFrac = fracPart.padEnd(decimals, '0').slice(0, decimals);
  const formatted = `${sign}${groupedInt}.${paddedFrac}`;
  return ccy ? `${ccy} ${formatted}` : formatted;
}

/**
 * Exact arbitrary-precision comparison via Big.js (-1, 0, 1).
 */
export function compareDecimal(a: DecimalString, b: DecimalString): -1 | 0 | 1 {
  const cmp = new Big(a).cmp(new Big(b));
  if (cmp < 0) return -1;
  if (cmp > 0) return 1;
  return 0;
}

/**
 * Returns true if value > 0, false otherwise.
 */
export function isPositiveDecimal(value: DecimalString | null | undefined): boolean {
  if (!value) return false;
  try {
    return new Big(value).gt(0);
  } catch {
    return false;
  }
}

/**
 * Returns true if value < 0, false otherwise.
 */
export function isNegativeDecimal(value: DecimalString | null | undefined): boolean {
  if (!value) return false;
  try {
    return new Big(value).lt(0);
  } catch {
    return false;
  }
}

/**
 * ONLY allowed conversion to JS number: strictly for chart coordinates & progress bar geometry.
 * Never use for displayed financial text.
 */
export function toChartNumber(value: DecimalString | null | undefined): number {
  if (!value) return 0;
  try {
    return Number(new Big(value).toString());
  } catch {
    return 0;
  }
}

/**
 * CSV formula-injection guard (frontend_spec §4.5 & Security P1-5).
 * Strips CR/LF in header metadata and prefixes dangerous leading characters with "'".
 */
export function sanitizeCsvHeaderValue(value: string): string {
  return value.replace(/[\r\n]/g, ' ');
}

export function sanitizeCsvCell(value: string): string {
  const ltrimmed = value.replace(/^\s+/, '');
  const isValidatedNegativeMoney = /^-\d+(\.\d+)?$/.test(value.trim());
  if (!isValidatedNegativeMoney && /^[=+\-@\t\r]/.test(ltrimmed)) {
    return `'${value}`;
  }
  return value;
}

/**
 * Split a DecimalString FX quote into big-figure prefix, 2 bold pip digits, and optional pipette
 * purely via string manipulation (zero float conversion).
 * Example: ("1.06265", 5) -> { big: "1.06", pips: "26", pipette: "5" }
 * Example: ("157.842", 3) -> { big: "157.", pips: "84", pipette: "2" }
 */
export function splitFxQuote(
  value: DecimalString | null | undefined,
  digits = 5,
): { big: string; pips: string; pipette: string } | null {
  const formatted = formatPrice(value, digits);
  if (formatted === '—') return null;
  if (digits === 5 || digits === 3) {
    const pipette = formatted.slice(-1);
    const pips = formatted.slice(-3, -1);
    const big = formatted.slice(0, -3);
    return { big, pips, pipette };
  }
  if (digits >= 2) {
    const pips = formatted.slice(-2);
    const big = formatted.slice(0, -2);
    return { big, pips, pipette: '' };
  }
  return { big: formatted, pips: '', pipette: '' };
}

/**
 * Exact signed distance in pips from `refPrice` to `target` using Big.js.
 */
export function pipDistance(
  target: DecimalString | null | undefined,
  refPrice: DecimalString | null | undefined,
  pipSize: DecimalString | null | undefined,
): string {
  if (!target || !refPrice || !pipSize) return '—';
  try {
    const pip = new Big(pipSize);
    if (pip.eq(0)) return '—';
    const diff = new Big(target).minus(new Big(refPrice)).div(pip);
    const fixed = diff.toFixed(1);
    return diff.gt(0) ? `+${fixed}` : fixed;
  } catch {
    return '—';
  }
}

/**
 * Format UTC ISO string as "YYYY-MM-DD HH:MM".
 */
export function formatUtcShort(iso: string | null | undefined): string {
  if (!iso) return '—';
  return iso.replace('T', ' ').slice(0, 16);
}

/**
 * Format UTC ISO string as "HH:MM" (or "HH:MM:SS" when `withSeconds` is true).
 */
export function formatUtcTime(iso: string | null | undefined, withSeconds = false): string {
  if (!iso) return '—';
  return withSeconds ? iso.slice(11, 19) : iso.slice(11, 16);
}

/**
 * Format signed USD PnL string purely via string/Big.js manipulation.
 */
export function formatSignedUsd(value: DecimalString | null | undefined): string {
  if (!value) return '—';
  const formatted = formatMoney(value, '$');
  if (isPositiveDecimal(value)) return `+${formatted}`;
  return formatted;
}

/**
 * Format R-multiple string cleanly (e.g. "+1.69R", "-1.00R").
 */
export function formatRMultiple(value: DecimalString | null | undefined): string {
  if (!value) return '—';
  const sign = isPositiveDecimal(value) ? '+' : '';
  return `${sign}${formatPrice(value, 2)}R`;
}
