import { Link, useLocation } from 'react-router-dom';
import { AuthShell, AuthStepIndicator } from '@/components/auth';
import { parseOtpRouteState } from '@/lib/authFlowState';

export function OtpVerifyPage() {
  const location = useLocation();
  const routeState = parseOtpRouteState(location.state);
  const purpose = routeState?.purpose ?? 'signup';
  const steps =
    purpose === 'signup'
      ? ['Account Details', 'Verify OTP', 'Demo Console']
      : ['Identify', 'Verify OTP', 'New Password'];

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
      <div className="text-xs text-[#9AA7B4]">Preparing verification challenge...</div>
    </AuthShell>
  );
}
