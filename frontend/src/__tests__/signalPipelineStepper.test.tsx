import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SignalPipelineStepper } from '@/components/intelligence/SignalPipelineStepper';

describe('SignalPipelineStepper', () => {
  it('renders all 6 no-self-approval pipeline stages', () => {
    render(<SignalPipelineStepper activeStage={4} />);
    expect(screen.getByText('1. Candle')).toBeInTheDocument();
    expect(screen.getByText('4. Independent Eval')).toBeInTheDocument();
    expect(screen.getByText('6. Ed25519 Order')).toBeInTheDocument();
  });
});
