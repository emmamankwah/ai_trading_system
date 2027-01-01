import { describe, expect, it } from 'vitest';
import { DashboardWsClient } from '@/lib/ws';

describe('DashboardWsClient lifecycle safety', () => {
  it('instantiates and stops cleanly without throwing before start', () => {
    const client = new DashboardWsClient('dashboard');
    expect(() => client.stop()).not.toThrow();
  });
});
