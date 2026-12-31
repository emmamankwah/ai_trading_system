import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AuthAlert, AuthShell, FormField, PasswordInput } from '@/components/auth';
import { apiFetch, setCsrfToken } from '@/lib/api';
import { extractFieldErrors, loginSchema } from '@/lib/authValidation';

export function LoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const parsed = loginSchema.safeParse({ username, password });
    if (!parsed.success) {
      setFieldErrors(extractFieldErrors(parsed.error));
      return;
    }
    setFieldErrors({});
    setSubmitting(true);
    const pwd = parsed.data.password;
    setPassword('');
    try {
      const res = await apiFetch<{ csrf_token?: string }>('/api/v1/auth/login', {
        method: 'POST',
        body: { username, password: pwd },
        producerPhase: 'Phase 6',
      });
      if (res.csrf_token) setCsrfToken(res.csrf_token);
      navigate('/overview');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Operator & Viewer Sign-In"
      subtitle="Authenticate to access the AI Forex Demo Trading Command Center."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {error && <AuthAlert tone="error" message={error} />}

        <FormField id="login-username" label="Username or Email" required>
          <input
            id="login-username"
            type="text"
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            className="w-full rounded-md border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3] hover:border-[#3B495F] focus:border-[#58A6FF]"
          />
        </FormField>

        <FormField id="login-password" label="Password" error={fieldErrors.password} required>
          <PasswordInput
            id="login-password"
            value={password}
            onChange={setPassword}
            autoComplete="current-password"
            placeholder="Enter your password"
            invalid={Boolean(fieldErrors.password)}
            describedBy={fieldErrors.password ? 'login-password-error' : undefined}
            required
          />
        </FormField>

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-[#58A6FF] px-4 py-2.5 text-sm font-semibold text-[#0B0F14] transition-colors hover:bg-[#79B8FF] disabled:opacity-50"
        >
          {submitting ? 'Signing in...' : 'Sign In (Demo Dashboard)'}
        </button>
      </form>
    </AuthShell>
  );
}
