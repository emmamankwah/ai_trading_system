import { useState } from 'react';
import { Clock } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AuthAlert,
  AuthShell,
  AuthStepIndicator,
  DevOtpBanner,
  OtpInput,
} from '@/components/auth';
import { useVerifyOtpMutation } from '@/hooks/useAuthMutations';
import { useOtpTimer } from '@/hooks/useOtpTimer';
import { resendOtpRequest } from '@/lib/authApi';
import { parseOtpRouteState } from '@/lib/authFlowState';
import { otpCodeSchema } from '@/lib/authValidation';

export function OtpVerifyPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const verifyOtpMutation = useVerifyOtpMutation();
  const routeState = parseOtpRouteState(location.state);
  const purpose = routeState?.purpose ?? 'signup';
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [infoMessage, setInfoMessage] = useState<string | null>(null);
  const [devCode, setDevCode] = useState<string | null>(routeState?.devOtpPreview ?? null);
  const [deliveryChannel, setDeliveryChannel] = useState<'email' | 'local_dev_preview' | undefined>(
    routeState?.deliveryChannel,
  );
  const [attemptsLocked, setAttemptsLocked] = useState(false);
  const timer = useOtpTimer(
    routeState?.expiresInSeconds ?? 600,
    routeState?.resendCooldownSeconds ?? 30,
  );
  const steps =
    purpose === 'signup'
      ? ['Account Details', 'Verify OTP', 'Demo Console']
      : ['Identify', 'Verify OTP', 'New Password'];

  async function handleVerify() {
    if (!routeState?.challengeId) {
      setError('No active verification challenge found. Please restart the flow.');
      return;
    }
    const parsed = otpCodeSchema.safeParse({ code });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? 'Enter a valid 6-digit code');
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const res = await verifyOtpMutation.mutateAsync({
        challenge_id: routeState.challengeId,
        code: parsed.data.code,
      });
      if (res.purpose === 'signup') {
        navigate('/overview');
        return;
      }
      if (res.reset_token) {
        navigate('/forgot-password', {
          state: { mode: 'reset', resetToken: res.reset_token },
        });
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Verification failed.';
      if (msg.toLowerCase().includes('maximum verification attempts')) {
        setAttemptsLocked(true);
      }
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    if (!routeState?.challengeId || !timer.canResend) return;
    setError(null);
    setInfoMessage(null);
    setResending(true);
    try {
      const res = await resendOtpRequest({ challenge_id: routeState.challengeId });
      timer.resetTimers(res.expires_in_seconds, res.resend_cooldown_seconds);
      setDevCode(res.dev_otp_preview);
      setDeliveryChannel(res.delivery_channel);
      setCode('');
      setAttemptsLocked(false);
      setInfoMessage('A fresh 6-digit verification code has been issued.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to resend code right now.');
    } finally {
      setResending(false);
    }
  }

  return (
    <AuthShell
      title="Enter Verification Code"
      subtitle={
        routeState
          ? `We issued a 6-digit code for ${routeState.maskedEmail}.`
          : 'Complete your verification with a 6-digit one-time passcode.'
      }
      stepIndicator={<AuthStepIndicator steps={steps} currentStep={1} />}
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link
            to={purpose === 'signup' ? '/signup' : '/forgot-password'}
            className="text-fg-secondary hover:text-fg-primary"
          >
            ← Restart flow
          </Link>
          <Link to="/login" className="font-semibold text-accent-sky hover:underline">
            Back to sign in
          </Link>
        </div>
      }
    >
      {!routeState ? (
        <div className="space-y-4">
          <AuthAlert
            tone="warning"
            title="No active verification challenge"
            message="Start from Sign Up or Forgot Password to generate a fresh 6-digit OTP code."
          />
          <div className="flex flex-wrap gap-3">
            <Link
              to="/signup"
              className="flex-1 rounded-md bg-accent-primary px-4 py-2 text-center text-xs font-bold text-on-primary hover:bg-accent-primary-hover"
            >
              Go to Sign Up
            </Link>
            <Link
              to="/forgot-password"
              className="flex-1 rounded-md border border-hairline bg-canvas px-4 py-2 text-center text-xs font-semibold text-fg-primary hover:border-accent-sky/60"
            >
              Reset Password
            </Link>
          </div>
        </div>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void handleVerify();
          }}
          className="space-y-5"
          noValidate
        >
          {deliveryChannel === 'email' && routeState && (
            <AuthAlert
              tone="info"
              title="Check your email inbox"
              message={`A 6-digit verification code was sent to ${routeState.maskedEmail}.`}
            />
          )}
          {devCode && <DevOtpBanner code={devCode} onFillCode={(next) => setCode(next)} />}
          {infoMessage && <AuthAlert tone="success" message={infoMessage} />}
          {error && <AuthAlert tone="error" message={error} />}

          <div className="space-y-2">
            <OtpInput
              value={code}
              onChange={setCode}
              invalid={Boolean(error)}
              disabled={submitting || attemptsLocked}
            />
            {attemptsLocked && (
              <p role="alert" className="text-[11px] font-semibold text-gov-negative">
                Challenge locked after repeated failed attempts. Request a new OTP code below.
              </p>
            )}
            <div className="flex items-center justify-between text-[11px] text-fg-secondary">
              <span className="inline-flex items-center gap-1 font-mono-num">
                <Clock className="h-3.5 w-3.5 text-accent-sky" aria-hidden="true" />
                {timer.isExpired ? 'Code expired' : `Expires in ${timer.formattedExpiry}`}
              </span>
              <span>6 digits · paste supported</span>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting || timer.isExpired || attemptsLocked || code.length < 6}
            aria-busy={submitting}
            className="w-full rounded-md bg-accent-primary px-4 py-2.5 text-sm font-semibold text-on-primary transition-colors hover:bg-accent-primary-hover disabled:opacity-50"
          >
            {submitting ? 'Verifying...' : 'Verify Code'}
          </button>

          <div className="flex items-center justify-between border-t border-hairline pt-4 text-xs">
            <span className="text-fg-muted">Did not receive a code?</span>
            <button
              type="button"
              disabled={!timer.canResend || resending}
              onClick={() => void handleResend()}
              className="font-semibold text-accent-sky hover:underline disabled:text-fg-muted disabled:no-underline"
            >
              {resending
                ? 'Resending...'
                : timer.canResend
                  ? 'Resend OTP'
                  : `Resend in ${timer.cooldownIn}s`}
            </button>
          </div>
        </form>
      )}
    </AuthShell>
  );
}
