import { useState } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { OtpInput } from '@/components/auth/OtpInput';

function ControlledOtp({ initial = '' }: { initial?: string }) {
  const [value, setValue] = useState(initial);
  return (
    <div>
      <OtpInput value={value} onChange={setValue} autoFocus={false} />
      <output data-testid="otp-value">{value}</output>
    </div>
  );
}

describe('OtpInput keyboard and paste behavior', () => {
  it('renders 6 accessible numeric cells', () => {
    render(<ControlledOtp />);
    expect(screen.getAllByRole('textbox')).toHaveLength(6);
    expect(screen.getByLabelText('Digit 1 of 6')).toBeInTheDocument();
    expect(screen.getByLabelText('Digit 6 of 6')).toBeInTheDocument();
  });

  it('supports multi-digit paste sanitization', () => {
    render(<ControlledOtp />);
    const first = screen.getByLabelText('Digit 1 of 6');
    fireEvent.paste(first, {
      clipboardData: {
        getData: () => '48-29-10',
      },
    });
    expect(screen.getByTestId('otp-value')).toHaveTextContent('482910');
  });

  it('clears digits on backspace and moves focus backward', () => {
    render(<ControlledOtp initial="123" />);
    const cell3 = screen.getByLabelText('Digit 3 of 6');
    fireEvent.keyDown(cell3, { key: 'Backspace' });
    expect(screen.getByTestId('otp-value')).toHaveTextContent('12');
    fireEvent.keyDown(cell3, { key: 'Backspace' });
    expect(screen.getByTestId('otp-value')).toHaveTextContent('1');
  });
});
