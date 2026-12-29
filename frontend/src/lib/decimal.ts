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
