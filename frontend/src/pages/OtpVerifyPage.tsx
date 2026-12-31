import { useState } from 'react';
import { Clock } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AuthAlert, AuthShell, AuthStepIndicator, OtpInput } from '@/components/auth';
import { useOtpTimer } from '@/hooks/useOtpTimer';
import { verifyOtpRequest } from '@/lib/authApi';
import { parseOtpRouteState } from '@/lib/authFlowState';
import { otpCodeSchema } from '@/lib/authValidation';

export function OtpVerifyPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const routeState = parseOtpRouteState(location.state);
  const purpose = routeState?.purpose ?? 'signup';
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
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
      const res = await verifyOtpRequest({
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
      setError(err instanceof Error ? err.message : 'Verification failed.');
    } finally {
      setSubmitting(false);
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
            className="text-[#9AA7B4] hover:text-[#E6EDF3]"
          >
            ← Restart flow
          </Link>
          <Link to="/login" className="font-semibold text-[#58A6FF] hover:underline">
            Back to sign in
          </Link>
        </div>
      }
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void handleVerify();
        }}
        className="space-y-5"
        noValidate
      >
        {error && <AuthAlert tone="error" message={error} />}

        <div className="space-y-2">
          <OtpInput value={code} onChange={setCode} invalid={Boolean(error)} disabled={submitting} />
          <div className="flex items-center justify-between text-[11px] text-[#9AA7B4]">
            <span className="inline-flex items-center gap-1 font-mono-num">
              <Clock className="h-3.5 w-3.5 text-[#58A6FF]" aria-hidden="true" />
              {timer.isExpired ? 'Code expired' : `Expires in ${timer.formattedExpiry}`}
            </span>
            <span>6 digits · paste supported</span>
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting || timer.isExpired || code.length < 6}
          aria-busy={submitting}
          className="w-full rounded-md bg-[#58A6FF] px-4 py-2.5 text-sm font-semibold text-[#0B0F14] transition-colors hover:bg-[#79B8FF] disabled:opacity-50"
        >
          {submitting ? 'Verifying...' : 'Verify Code'}
        </button>
      </form>
    </AuthShell>
  );
}
