import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { PositionSlTpTrack } from '@/components/positions/PositionSlTpTrack';

describe('PositionSlTpTrack', () => {
  it('renders SL, Entry, and TP levels for BUY position', () => {
    render(
      <PositionSlTpTrack
        position={{
          position_id: 'p1',
          correlation_id: 'c1',
          execution_mode: 'paper_sim',
          symbol: 'EURUSD',
          side: 'BUY',
          open_lot: '0.30',
          remaining_lot: '0.30',
          entry_price: '1.10809',
          current_sl: '1.10659',
          current_tp: '1.11109',
          unrealized_pnl: '15.00',
          status: 'OPEN',
          opened_at_utc: '2026-10-05T14:00:00Z',
        }}
      />,
    );
    expect(screen.getByText('SL 1.10659')).toBeInTheDocument();
    expect(screen.getByText('Entry 1.10809')).toBeInTheDocument();
    expect(screen.getByText('TP 1.11109')).toBeInTheDocument();
  });
});
