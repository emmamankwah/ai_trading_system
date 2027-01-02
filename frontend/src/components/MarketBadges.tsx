import { formatMoney, isNegativeDecimal, isPositiveDecimal } from '@/lib/decimal';
import type { DecimalString } from '@/types/domain';

interface SideBadgeProps {
  side: string;
}

export function SideBadge({ side }: SideBadgeProps) {
  const normalized = side.toUpperCase();
  const cls =
    normalized === 'BUY'
      ? 'border-market-bull/45 bg-market-bull/14 text-market-bull'
      : normalized === 'SELL'
        ? 'border-market-bear/45 bg-market-bear/14 text-market-bear'
        : 'border-hairline bg-surface-2 text-fg-secondary';

  return (
    <span
      className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[11px] font-semibold tracking-wide ${cls}`}
    >
      {normalized}
    </span>
  );
}

interface SignedPnlProps {
  value: DecimalString | null | undefined;
  ccy?: string;
  showArrow?: boolean;
  className?: string;
}

export function SignedPnl({ value, ccy, showArrow = true, className = '' }: SignedPnlProps) {
  if (value === null || value === undefined || value === '') {
    return <span className={`font-mono-num text-fg-muted ${className}`}>—</span>;
  }
  const pos = isPositiveDecimal(value);
  const neg = isNegativeDecimal(value);
  const color = pos ? 'text-market-bull' : neg ? 'text-market-bear' : 'text-fg-primary';
  const prefix = pos ? (showArrow ? '▲ +' : '+') : neg ? (showArrow ? '▼ ' : '') : '';

  return (
    <span className={`font-mono-num font-semibold whitespace-nowrap ${color} ${className}`}>
      {prefix}
      {formatMoney(value, ccy)}
    </span>
  );
}
