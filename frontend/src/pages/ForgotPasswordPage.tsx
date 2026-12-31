import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AuthAlert,
  AuthShell,
  AuthStepIndicator,
  FormField,
  PasswordInput,
  PasswordStrengthMeter,
} from '@/components/auth';
import { forgotPasswordRequest, resetPasswordRequest } from '@/lib/authApi';
import { parseResetRouteState } from '@/lib/authFlowState';
import {
  extractFieldErrors,
  forgotPasswordSchema,
  resetPasswordSchema,
} from '@/lib/authValidation';
import type { OtpRouteState } from '@/types/auth';

const RECOVERY_STEPS = ['Identify', 'Verify OTP', 'New Password'];

export function ForgotPasswordPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const resetRoute = parseResetRouteState(location.state);
  const isResetStep = Boolean(resetRoute?.resetToken);

  const [identifier, setIdentifier] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resetDone, setResetDone] = useState(false);

  async function handleRequestCode(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const parsed = forgotPasswordSchema.safeParse({ identifier });
    if (!parsed.success) {
      setFieldErrors(extractFieldErrors(parsed.error));
      return;
    }
    setFieldErrors({});
    setSubmitting(true);
    try {
      const res = await forgotPasswordRequest({ identifier: parsed.data.identifier });
      const state: OtpRouteState = {
        challengeId: res.challenge_id,
        purpose: 'password_reset',
        maskedEmail: res.masked_email,
        expiresInSeconds: res.expires_in_seconds,
        resendCooldownSeconds: res.resend_cooldown_seconds,
        deliveryChannel: res.delivery_channel,
        devOtpPreview: res.dev_otp_preview,
      };
      navigate('/verify-otp', { state });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start password recovery.');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResetPassword(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const parsed = resetPasswordSchema.safeParse({
      new_password: newPassword,
      confirmPassword,
    });
    if (!parsed.success) {
      setFieldErrors(extractFieldErrors(parsed.error));
      return;
    }
    setFieldErrors({});
    if (!resetRoute?.resetToken) {
      setError('Missing reset token. Please restart password recovery.');
      return;
    }
    setSubmitting(true);
    try {
      await resetPasswordRequest({
        reset_token: resetRoute.resetToken,
        new_password: parsed.data.new_password,
      });
      setNewPassword('');
      setConfirmPassword('');
      setResetDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reset password.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title={isResetStep ? 'Set a New Password' : 'Reset Your Password'}
      subtitle={
        isResetStep
          ? 'Your OTP is verified. Choose a strong password to revoke previous sessions and regain access.'
          : 'Enter your username or email to receive a 6-digit recovery code.'
      }
      stepIndicator={<AuthStepIndicator steps={RECOVERY_STEPS} currentStep={isResetStep ? 2 : 0} />}
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link to="/login" className="font-semibold text-[#58A6FF] hover:underline">
            ← Back to sign in
          </Link>
          <Link to="/signup" className="text-[#9AA7B4] hover:text-[#E6EDF3]">
            Create account
          </Link>
        </div>
      }
    >
      {resetDone ? (
        <div className="space-y-4">
          <AuthAlert
            tone="success"
            title="Password reset complete"
            message="Your password has been updated and all prior sessions were revoked."
          />
          <button
            type="button"
            onClick={() => navigate('/login', { state: { passwordResetSuccess: true } })}
            className="w-full rounded-md bg-[#3FB950] px-4 py-2.5 text-sm font-bold text-[#0B0F14] transition-colors hover:bg-[#56D364]"
          >
            Continue to Sign In
          </button>
        </div>
      ) : isResetStep ? (
        <form onSubmit={(e) => void handleResetPassword(e)} className="space-y-4" noValidate>
          {error && <AuthAlert tone="error" message={error} />}

          <FormField
            id="reset-new-password"
            label="New Password"
            error={fieldErrors.new_password}
            required
          >
            <PasswordInput
              id="reset-new-password"
              value={newPassword}
              onChange={setNewPassword}
              autoComplete="new-password"
              placeholder="Create a strong new password"
              invalid={Boolean(fieldErrors.new_password)}
              required
            />
          </FormField>

          <PasswordStrengthMeter password={newPassword} />

          <FormField
            id="reset-confirm-password"
            label="Confirm New Password"
            error={fieldErrors.confirmPassword}
            required
          >
            <PasswordInput
              id="reset-confirm-password"
              value={confirmPassword}
              onChange={setConfirmPassword}
              autoComplete="new-password"
              placeholder="Re-enter your new password"
              invalid={Boolean(fieldErrors.confirmPassword)}
              required
            />
          </FormField>

          <button
            type="submit"
            disabled={submitting}
            aria-busy={submitting}
            className="w-full rounded-md bg-[#58A6FF] px-4 py-2.5 text-sm font-semibold text-[#0B0F14] transition-colors hover:bg-[#79B8FF] disabled:opacity-50"
          >
            {submitting ? 'Updating password...' : 'Update Password & Revoke Sessions'}
          </button>
        </form>
      ) : (
        <form onSubmit={(e) => void handleRequestCode(e)} className="space-y-4" noValidate>
        {error && <AuthAlert tone="error" message={error} />}

        <FormField
          id="recovery-identifier"
          label="Username or Registered Email"
          error={fieldErrors.identifier}
          hint="For privacy, the response is identical whether or not the account exists."
          required
        >
          <input
            id="recovery-identifier"
            type="text"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            autoComplete="username"
            placeholder="operator or name@example.com"
            aria-invalid={Boolean(fieldErrors.identifier) || undefined}
            className="w-full rounded-md border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3] placeholder:text-[#7D8A99]/70 focus:border-[#58A6FF]"
          />
        </FormField>

        <button
          type="submit"
          disabled={submitting}
          aria-busy={submitting}
          className="w-full rounded-md bg-[#58A6FF] px-4 py-2.5 text-sm font-semibold text-[#0B0F14] transition-colors hover:bg-[#79B8FF] disabled:opacity-50"
        >
          {submitting ? 'Sending code...' : 'Send 6-Digit Recovery Code'}
        </button>
        <p className="rounded-md border border-[#2A3444] bg-[#0B0F14]/70 px-3 py-2 text-[11px] text-[#7D8A99]">
          Recovery tokens are single-use and expire after 15 minutes. Completing a reset immediately
          signs out every active session.
        </p>
        </form>
      )}
    </AuthShell>
  );
}
