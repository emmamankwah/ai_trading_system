import { describe, expect, it } from 'vitest';
import { formatRMultiple, formatSignedUsd } from '@/lib/decimal';
import { getQueryKeysForDashboardEvent } from '@/lib/ws';

describe('decimal PnL/R formatters and WS invalidation mapping', () => {
  it('formats signed USD PnL and R-multiples cleanly', () => {
    expect(formatSignedUsd('84.30')).toBe('+$ 84.30');
    expect(formatSignedUsd('-50.10')).toBe('$-50.10'.replace('$-', '$ -'));
    expect(formatSignedUsd(null)).toBe('—');
    expect(formatRMultiple('1.69')).toBe('+1.69R');
    expect(formatRMultiple('-1.00')).toBe('-1.00R');
  });

  it('maps dashboard WS events to expected React Query cache keys', () => {
    expect(getQueryKeysForDashboardEvent('strategy.signal.updated')).toEqual([
      ['intelligence', 'signals'],
      ['intelligence', 'status'],
    ]);
    expect(getQueryKeysForDashboardEvent('safety.approval.pending')).toEqual([
      ['safety', 'approvals'],
      ['intelligence', 'status'],
    ]);
    expect(getQueryKeysForDashboardEvent('execution.order.updated')).toEqual([
      ['trades'],
      ['portfolio'],
      ['audit', 'events'],
    ]);
    expect(getQueryKeysForDashboardEvent('unknown.event')).toEqual([]);
  });
});
