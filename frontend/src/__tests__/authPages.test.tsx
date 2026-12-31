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

describe('LoginPage and SignupPage flows', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders upgraded LoginPage with safety banner, reset success notice, and links', () => {
    renderAt('/login', { passwordResetSuccess: true });
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    expect(screen.getByText(/Password updated/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Forgot password\?/i })).toHaveAttribute(
      'href',
      '/forgot-password',
    );
    expect(screen.getByRole('link', { name: /Create account/i })).toHaveAttribute('href', '/signup');
  });

  it('submits SignupPage and routes to /verify-otp with challenge state', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          challenge_id: 'chl_test_123',
          purpose: 'signup',
          masked_email: 'a***e@e***.com',
          expires_in_seconds: 600,
          resend_cooldown_seconds: 30,
          dev_otp_preview: '654321',
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderAt('/signup');
    expect(screen.getByText(/DEMO MODE ONLY — NO REAL MONEY/i)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Alice Demo' } });
    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: 'alice_demo' } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: 'alice@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Password/i), { target: { value: 'Strong!Pass1' } });
    fireEvent.change(screen.getByLabelText(/Confirm Password/i), {
      target: { value: 'Strong!Pass1' },
    });
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Create Account & Send OTP/i }));

    await waitFor(() => {
      expect(screen.getByText(/Enter Verification Code/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/654321/)).toBeInTheDocument();
  });

  it('renders the real SMTP error message when signup returns structured 503', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          code: 'HTTP_503',
          message: 'Unable to send verification email via SMTP. Check SMTP settings.',
          request_id: 'req-1',
        }),
        { status: 503, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderAt('/signup');
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Alice Demo' } });
    fireEvent.change(screen.getByLabelText(/Username/i), { target: { value: 'alice_demo' } });
    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: 'alice@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Password/i), { target: { value: 'Strong!Pass1' } });
    fireEvent.change(screen.getByLabelText(/Confirm Password/i), {
      target: { value: 'Strong!Pass1' },
    });
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Create Account & Send OTP/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Unable to send verification email via SMTP\. Check SMTP settings\./i),
      ).toBeInTheDocument();
    });
    expect(screen.queryByText(/not yet implemented/i)).not.toBeInTheDocument();
  });
});
