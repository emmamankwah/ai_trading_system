import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AuthAlert, AuthShell, FormField, PasswordInput } from '@/components/auth';
import { useLoginMutation } from '@/hooks/useAuthMutations';
import {
  parseLoginRouteState,
  readRememberedUsername,
  saveRememberedUsername,
} from '@/lib/authFlowState';
import { extractFieldErrors, loginSchema } from '@/lib/authValidation';

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const routeState = parseLoginRouteState(location.state);
  const loginMutation = useLoginMutation();
  const [username, setUsername] = useState(() => readRememberedUsername());
  const [rememberUsername, setRememberUsername] = useState(() => Boolean(readRememberedUsername()));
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
      saveRememberedUsername(rememberUsername ? parsed.data.username : null);
      await loginMutation.mutateAsync({ username: parsed.data.username, password: pwd });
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
      footer={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>
            Need demo access?{' '}
            <Link to="/signup" className="font-semibold text-accent-sky hover:underline">
              Create account
            </Link>
          </span>
          <Link to="/" className="text-fg-secondary hover:text-fg-primary">
            ← Back to home
          </Link>
        </div>
      }
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4" noValidate>
        {routeState?.passwordResetSuccess && (
          <AuthAlert
            tone="success"
            title="Password updated"
            message="Your previous sessions were revoked. Sign in with your new password."
          />
        )}
        {routeState?.notice && <AuthAlert tone="info" message={routeState.notice} />}
        {error && <AuthAlert tone="error" message={error} />}

        <FormField
          id="login-username"
          label="Username or Email"
          error={fieldErrors.username}
          required
        >
          <input
            id="login-username"
            type="text"
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            placeholder="operator or name@example.com"
            aria-invalid={Boolean(fieldErrors.username) || undefined}
            aria-describedby={fieldErrors.username ? 'login-username-error' : undefined}
            className={`w-full rounded-md border bg-canvas px-3 py-2 text-sm text-fg-primary placeholder:text-fg-muted transition-colors ${
              fieldErrors.username
                ? 'border-gov-negative focus:border-gov-negative'
                : 'border-hairline hover:border-border-strong focus:border-accent-sky'
            }`}
          />
        </FormField>

        <FormField
          id="login-password"
          label="Password"
          error={fieldErrors.password}
          rightSlot={
            <Link to="/forgot-password" className="text-[11px] font-medium text-accent-sky hover:underline">
              Forgot password?
            </Link>
          }
          required
        >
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

        <label className="flex cursor-pointer items-center gap-2 text-xs text-fg-secondary">
          <input
            type="checkbox"
            checked={rememberUsername}
            onChange={(e) => setRememberUsername(e.target.checked)}
            className="h-3.5 w-3.5 rounded border-hairline bg-canvas accent-accent-primary"
          />
          Remember username on this device (never stores passwords)
        </label>

        <button
          type="submit"
          disabled={submitting}
          aria-busy={submitting}
          className="w-full rounded-md bg-accent-primary px-4 py-2.5 text-sm font-semibold text-on-primary transition-colors hover:bg-accent-primary-hover disabled:opacity-50"
        >
          {submitting ? 'Signing in...' : 'Sign In (Demo Dashboard)'}
        </button>

        <p className="rounded-md border border-hairline bg-canvas/70 px-3 py-2 text-[11px] text-fg-muted">
          Demo RBAC enforced server-side. Broker credentials are never requested on this form.
        </p>
        <div role="status" aria-live="polite" className="sr-only">
          {submitting ? 'Authenticating demo session' : ''}
        </div>
      </form>
    </AuthShell>
  );
}
