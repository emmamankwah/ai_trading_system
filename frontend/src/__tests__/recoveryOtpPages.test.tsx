import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from '@/App';

function renderAt(route: string, state?: unknown) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[{ pathname: route, state }]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('ForgotPasswordPage and OtpVerifyPage flows', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows recovery fallback when /verify-otp is opened without an active challenge', () => {
    renderAt('/verify-otp');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    expect(screen.getByText(/No active verification challenge/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Go to Sign Up/i })).toHaveAttribute('href', '/signup');
  });

  it('auto-fills dev OTP preview and transitions password reset flow to new password step', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          verified: true,
          purpose: 'password_reset',
          message: 'Verification code accepted.',
          reset_token: 'rst_single_use_tok',
          session: null,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderAt('/verify-otp', {
      challengeId: 'chl_reset_1',
      purpose: 'password_reset',
      maskedEmail: 'a***e@e***.com',
      expiresInSeconds: 600,
      resendCooldownSeconds: 30,
      devOtpPreview: '123456',
    });

    fireEvent.click(screen.getByRole('button', { name: /Auto-fill/i }));
    fireEvent.click(screen.getByRole('button', { name: /Verify Code/i }));

    await waitFor(() => {
      expect(screen.getByText(/Set a New Password/i)).toBeInTheDocument();
    });
  });

  it('submits forgot-password request and renders reset step on token state', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          message: 'If an account matches, a 6-digit verification code has been issued.',
          challenge_id: 'chl_fp_99',
          masked_email: 'o***r@l***.demo',
          expires_in_seconds: 600,
          resend_cooldown_seconds: 30,
          dev_otp_preview: '777888',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderAt('/forgot-password');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Username or Registered Email/i), {
      target: { value: 'op' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Send 6-Digit Recovery Code/i }));

    await waitFor(() => {
      expect(screen.getByText(/Enter Verification Code/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/777888/)).toBeInTheDocument();
  });

  it('displays email inbox prompt when OTP delivery_channel is email', () => {
    renderAt('/verify-otp', {
      challengeId: 'chl_email_1',
      purpose: 'signup',
      maskedEmail: 'g***r@g***.com',
      expiresInSeconds: 600,
      resendCooldownSeconds: 30,
      deliveryChannel: 'email',
      devOtpPreview: null,
    });
    expect(screen.getByText(/Check your email inbox/i)).toBeInTheDocument();
    expect(screen.queryByText(/Local dev preview code/i)).not.toBeInTheDocument();
  });
});
