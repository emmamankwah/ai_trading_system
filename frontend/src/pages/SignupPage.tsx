import { Link } from 'react-router-dom';
import { AuthShell, AuthStepIndicator } from '@/components/auth';

const SIGNUP_STEPS = ['Account Details', 'Verify OTP', 'Demo Console'];

export function SignupPage() {
  return (
    <AuthShell
      title="Create Demo Viewer Account"
      subtitle="Register for read-only access to the AI Forex Demo Trading Dashboard."
      stepIndicator={<AuthStepIndicator steps={SIGNUP_STEPS} currentStep={0} />}
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-[#58A6FF] hover:underline">
              Sign in
            </Link>
          </span>
          <Link to="/" className="text-[#9AA7B4] hover:text-[#E6EDF3]">
            ← Back to home
          </Link>
        </div>
      }
    >
      <div className="text-xs text-[#9AA7B4]">Preparing registration form...</div>
    </AuthShell>
  );
}
