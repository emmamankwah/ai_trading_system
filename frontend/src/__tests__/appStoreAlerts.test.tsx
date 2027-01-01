import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { useAppStore } from '@/stores/appStore';
import { SignalPipelineStepper } from '@/components/intelligence/SignalPipelineStepper';

describe('appStore alert & trade report tracking', () => {
  it('stores latestTradeReportId and unackedAlertsCount cleanly', () => {
    useAppStore.getState().setLatestTradeReportId('rep-1');
    useAppStore.getState().setUnackedAlertsCount(3);
    expect(useAppStore.getState().latestTradeReportId).toBe('rep-1');
    expect(useAppStore.getState().unackedAlertsCount).toBe(3);

    render(<SignalPipelineStepper activeStage={6} />);
    expect(screen.getByText('6. Ed25519 Order')).toBeInTheDocument();
  });
});
