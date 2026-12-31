import type { LoginRouteState, OtpRouteState, ResetRouteState } from '@/types/auth';

const REMEMBERED_USER_KEY = 'aifx_remembered_username_v1';

export function readRememberedUsername(): string {
  try {
    return window.localStorage.getItem(REMEMBERED_USER_KEY) ?? '';
  } catch {
    return '';
  }
}

export function saveRememberedUsername(username: string | null): void {
  try {
    if (username && username.trim()) {
      window.localStorage.setItem(REMEMBERED_USER_KEY, username.trim());
    } else {
      window.localStorage.removeItem(REMEMBERED_USER_KEY);
    }
  } catch {
    // Ignore storage unavailability
  }
}

export function parseOtpRouteState(state: unknown): OtpRouteState | null {
  if (!state || typeof state !== 'object') return null;
  const candidate = state as Partial<OtpRouteState>;
  if (
    typeof candidate.challengeId !== 'string' ||
    !candidate.challengeId ||
    (candidate.purpose !== 'signup' && candidate.purpose !== 'password_reset') ||
    typeof candidate.maskedEmail !== 'string'
  ) {
    return null;
  }
  return {
    challengeId: candidate.challengeId,
    purpose: candidate.purpose,
    maskedEmail: candidate.maskedEmail,
    expiresInSeconds:
      typeof candidate.expiresInSeconds === 'number' && candidate.expiresInSeconds > 0
        ? candidate.expiresInSeconds
        : 600,
    resendCooldownSeconds:
      typeof candidate.resendCooldownSeconds === 'number' && candidate.resendCooldownSeconds >= 0
        ? candidate.resendCooldownSeconds
        : 30,
    deliveryChannel:
      candidate.deliveryChannel === 'email' || candidate.deliveryChannel === 'local_dev_preview'
        ? candidate.deliveryChannel
        : undefined,
    devOtpPreview: typeof candidate.devOtpPreview === 'string' ? candidate.devOtpPreview : null,
  };
}

export function parseResetRouteState(state: unknown): ResetRouteState | null {
  if (!state || typeof state !== 'object') return null;
  const candidate = state as Partial<ResetRouteState>;
  if (candidate.mode !== 'reset' || typeof candidate.resetToken !== 'string' || !candidate.resetToken) {
    return null;
  }
  return {
    mode: 'reset',
    resetToken: candidate.resetToken,
  };
}

export function parseLoginRouteState(state: unknown): LoginRouteState | null {
  if (!state || typeof state !== 'object') return null;
  const candidate = state as Partial<LoginRouteState>;
  return {
    passwordResetSuccess: Boolean(candidate.passwordResetSuccess),
    verifiedSignup: Boolean(candidate.verifiedSignup),
    notice: typeof candidate.notice === 'string' ? candidate.notice : undefined,
  };
}
