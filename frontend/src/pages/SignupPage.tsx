import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AuthShell,
  AuthStepIndicator,
  FormField,
  PasswordInput,
  PasswordStrengthMeter,
} from '@/components/auth';

const SIGNUP_STEPS = ['Account Details', 'Verify OTP', 'Demo Console'];

export function SignupPage() {
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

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
      <form className="space-y-4" noValidate>
        <FormField id="signup-full-name" label="Full Name" error={fieldErrors.full_name} required>
          <input
            id="signup-full-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Alex Morgan"
            aria-invalid={Boolean(fieldErrors.full_name) || undefined}
            className="w-full rounded-md border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3] placeholder:text-[#7D8A99]/70 focus:border-[#58A6FF]"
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
              className="w-full rounded-md border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3] placeholder:text-[#7D8A99]/70 focus:border-[#58A6FF]"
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
              className="w-full rounded-md border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3] placeholder:text-[#7D8A99]/70 focus:border-[#58A6FF]"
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
            required
          />
        </FormField>
      </form>
    </AuthShell>
  );
}
