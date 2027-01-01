import { describe, expect, it } from 'vitest';

function escapeCsvCell(raw: string): string {
  const safe = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
  return `"${safe.replace(/"/g, '""')}"`;
}

describe('CSV formula injection neutralization', () => {
  it('prefixes spreadsheet formula starters with single quote', () => {
    expect(escapeCsvCell('=CMD|calc')).toBe('"\'=CMD|calc"');
    expect(escapeCsvCell('+1+2')).toBe('"\'+1+2"');
    expect(escapeCsvCell('@SUM(A1)')).toBe('"\'@SUM(A1)"');
    expect(escapeCsvCell('EURUSD')).toBe('"EURUSD"');
  });
});
