import { Link } from 'react-router-dom';
import { AuthShell, AuthStepIndicator } from '@/components/auth';

const RECOVERY_STEPS = ['Identify', 'Verify OTP', 'New Password'];

export function ForgotPasswordPage() {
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
      <div className="text-xs text-[#9AA7B4]">Loading recovery workflow...</div>
    </AuthShell>
  );
}
