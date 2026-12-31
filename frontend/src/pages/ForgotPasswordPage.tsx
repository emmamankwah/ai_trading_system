import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AuthAlert, AuthShell, AuthStepIndicator, FormField } from '@/components/auth';
import { forgotPasswordRequest } from '@/lib/authApi';
import { extractFieldErrors, forgotPasswordSchema } from '@/lib/authValidation';
import type { OtpRouteState } from '@/types/auth';

const RECOVERY_STEPS = ['Identify', 'Verify OTP', 'New Password'];

export function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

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
        devOtpPreview: res.dev_otp_preview,
      };
      navigate('/verify-otp', { state });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start password recovery.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Reset Your Password"
      subtitle="Enter your username or email to receive a 6-digit recovery code."
      stepIndicator={<AuthStepIndicator steps={RECOVERY_STEPS} currentStep={0} />}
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
      </form>
    </AuthShell>
  );
}
