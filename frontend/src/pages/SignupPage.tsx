import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import {
  AuthAlert,
  AuthShell,
  AuthStepIndicator,
  FormField,
  PasswordInput,
  PasswordStrengthMeter,
} from '@/components/auth';
import { signupRequest } from '@/lib/authApi';
import type { OtpRouteState } from '@/types/auth';
import { extractFieldErrors, signupSchema } from '@/lib/authValidation';

const SIGNUP_STEPS = ['Account Details', 'Verify OTP', 'Demo Console'];

export function SignupPage() {
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setServerError(null);
    const parsed = signupSchema.safeParse({
      full_name: fullName,
      username,
      email,
      password,
      confirmPassword,
      accepted_demo_terms: acceptedTerms,
    });
    if (!parsed.success) {
      setFieldErrors(extractFieldErrors(parsed.error));
      return;
    }
    setFieldErrors({});
    setSubmitting(true);
    try {
      const res = await signupRequest({
        full_name: parsed.data.full_name,
        username: parsed.data.username,
        email: parsed.data.email,
        password: parsed.data.password,
        accepted_demo_terms: parsed.data.accepted_demo_terms,
      });
      setPassword('');
      setConfirmPassword('');
      const state: OtpRouteState = {
        challengeId: res.challenge_id,
        purpose: 'signup',
        maskedEmail: res.masked_email,
        expiresInSeconds: res.expires_in_seconds,
        resendCooldownSeconds: res.resend_cooldown_seconds,
        deliveryChannel: res.delivery_channel,
        devOtpPreview: res.dev_otp_preview,
      };
      navigate('/verify-otp', { state });
    } catch (err) {
      setServerError(
        err instanceof Error
          ? err.message
          : 'Unable to create your demo account. Please check your details and try again.',
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Create Demo Viewer Account"
      subtitle="Register for read-only access to the AI Forex Demo Trading Dashboard."
      stepIndicator={<AuthStepIndicator steps={SIGNUP_STEPS} currentStep={0} />}
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-accent-sky hover:underline">
              Sign in
            </Link>
          </span>
          <Link to="/" className="text-fg-secondary hover:text-fg-primary">
            ← Back to home
          </Link>
        </div>
      }
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4" noValidate>
        {serverError && <AuthAlert tone="error" message={serverError} />}
        <FormField id="signup-full-name" label="Full Name" error={fieldErrors.full_name} required>
          <input
            id="signup-full-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Alex Morgan"
            aria-invalid={Boolean(fieldErrors.full_name) || undefined}
            aria-describedby={fieldErrors.full_name ? 'signup-full-name-error' : undefined}
            className="w-full rounded-md border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted focus:border-accent-sky"
          />
        </FormField>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField id="signup-username" label="Username" error={fieldErrors.username} required>
            <input
              id="signup-username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="alex_demo"
              aria-invalid={Boolean(fieldErrors.username) || undefined}
              aria-describedby={fieldErrors.username ? 'signup-username-error' : undefined}
              className="w-full rounded-md border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted focus:border-accent-sky"
            />
          </FormField>

          <FormField id="signup-email" label="Email" error={fieldErrors.email} required>
            <input
              id="signup-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex@example.com"
              aria-invalid={Boolean(fieldErrors.email) || undefined}
              aria-describedby={fieldErrors.email ? 'signup-email-error' : undefined}
              className="w-full rounded-md border border-hairline bg-canvas px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted focus:border-accent-sky"
            />
          </FormField>
        </div>
        <FormField id="signup-password" label="Password" error={fieldErrors.password} required>
          <PasswordInput
            id="signup-password"
            value={password}
            onChange={setPassword}
            autoComplete="new-password"
            placeholder="Create a strong password"
            invalid={Boolean(fieldErrors.password)}
            describedBy={fieldErrors.password ? 'signup-password-error' : undefined}
            required
          />
        </FormField>

        <PasswordStrengthMeter password={password} />

        <FormField
          id="signup-confirm-password"
          label="Confirm Password"
          error={fieldErrors.confirmPassword}
          required
        >
          <PasswordInput
            id="signup-confirm-password"
            value={confirmPassword}
            onChange={setConfirmPassword}
            autoComplete="new-password"
            placeholder="Re-enter your password"
            invalid={Boolean(fieldErrors.confirmPassword)}
            describedBy={fieldErrors.confirmPassword ? 'signup-confirm-password-error' : undefined}
            required
          />
        </FormField>
        <div className="flex items-start gap-2 rounded-md border border-gov-positive/35 bg-gov-positive/10 p-2.5 text-[11px] text-fg-secondary">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-gov-positive" aria-hidden="true" />
          <span>
            Role assigned on verification: <strong className="text-gov-positive">viewer</strong>{' '}
            (read-only). Operator actions require out-of-band provisioning.
          </span>
        </div>

        <div className="space-y-1">
          <label className="flex cursor-pointer items-start gap-2 text-xs text-fg-secondary">
            <input
              id="signup-terms"
              type="checkbox"
              checked={acceptedTerms}
              onChange={(e) => setAcceptedTerms(e.target.checked)}
              aria-invalid={Boolean(fieldErrors.accepted_demo_terms) || undefined}
              aria-describedby={fieldErrors.accepted_demo_terms ? 'signup-terms-error' : undefined}
              className="mt-0.5 h-3.5 w-3.5 rounded border-hairline bg-canvas accent-accent-primary"
            />
            <span>
              I acknowledge this platform operates in <strong>DEMO MODE ONLY</strong> with zero real
              money execution.
            </span>
          </label>
          {fieldErrors.accepted_demo_terms && (
            <p id="signup-terms-error" role="alert" className="text-[11px] font-medium text-gov-negative">
              {fieldErrors.accepted_demo_terms}
            </p>
          )}
        </div>
        {serverError?.toLowerCase().includes('already') && (
          <p className="text-[11px] text-fg-secondary">
            Already own this account?{' '}
            <Link to="/forgot-password" className="text-accent-sky hover:underline">
              Recover password
            </Link>
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          aria-busy={submitting}
          className="w-full rounded-md bg-accent-primary px-4 py-2.5 text-sm font-semibold text-on-primary transition-colors hover:bg-accent-primary-hover disabled:opacity-50"
        >
          {submitting ? 'Creating account...' : 'Create Account & Send OTP'}
        </button>
      </form>
    </AuthShell>
  );
}
