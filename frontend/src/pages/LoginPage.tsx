import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Lock } from 'lucide-react';
import { apiFetch, setCsrfToken } from '@/lib/api';

export function LoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    const pwd = password;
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
    <div className="flex min-h-screen flex-col bg-[#0B0F14] text-[#E6EDF3]">
      {/* Persistent safety header even on login page (spec §3.2 & §5.5) */}
      <header className="flex h-12 items-center justify-between border-b border-[#2A3444] bg-[#1A2230] px-4">
        <span className="inline-flex items-center gap-1.5 rounded bg-[#F2C94C] px-2.5 py-1 text-xs font-extrabold text-[#1A1300]">
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
          DEMO MODE ONLY — NO REAL MONEY
        </span>
        <span className="text-xs text-[#9AA7B4]">127.0.0.1 Local Operator Auth</span>
      </header>

      <main className="flex flex-1 items-center justify-center p-6">
        <form
          onSubmit={(e) => void handleSubmit(e)}
          className="w-full max-w-sm space-y-4 rounded-md border border-[#2A3444] bg-[#121821] p-6 shadow-xl"
        >
          <div className="flex items-center gap-2">
            <Lock className="h-5 w-5 text-[#58A6FF]" aria-hidden="true" />
            <h1 className="text-base font-semibold">AI Forex Operator Sign-In</h1>
          </div>

          {error && (
            <div
              role="alert"
              className="rounded border border-[#F85149]/50 bg-[#F85149]/10 p-2.5 text-xs text-[#F85149]"
            >
              {error}
            </div>
          )}

          <label className="block text-xs font-medium text-[#9AA7B4]">
            Username
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              className="mt-1 w-full rounded border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3]"
            />
          </label>

          <label className="block text-xs font-medium text-[#9AA7B4]">
            Password
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className="mt-1 w-full rounded border border-[#2A3444] bg-[#0B0F14] px-3 py-2 text-sm text-[#E6EDF3]"
            />
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded bg-[#58A6FF] px-4 py-2 text-sm font-semibold text-[#0B0F14] disabled:opacity-50"
          >
            {submitting ? 'Signing in...' : 'Sign In (Demo Dashboard)'}
          </button>
        </form>
      </main>
    </div>
  );
}
