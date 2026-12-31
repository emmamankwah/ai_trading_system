import { apiFetch, setCsrfToken } from '@/lib/api';
import type {
  ForgotPasswordPayload,
  ForgotPasswordResponse,
  LoginPayload,
  LoginResponse,
  ResendOtpPayload,
  ResendOtpResponse,
  ResetPasswordPayload,
  ResetPasswordResponse,
  SignupPayload,
  SignupChallengeResponse,
  VerifyOtpPayload,
  VerifyOtpResponse,
} from '@/types/auth';

export async function loginRequest(payload: LoginPayload): Promise<LoginResponse> {
  const res = await apiFetch<LoginResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
  if (res.csrf_token) {
    setCsrfToken(res.csrf_token);
  }
  return res;
}

export async function signupRequest(payload: SignupPayload): Promise<SignupChallengeResponse> {
  return apiFetch<SignupChallengeResponse>('/api/v1/auth/signup', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
}

export async function forgotPasswordRequest(
  payload: ForgotPasswordPayload,
): Promise<ForgotPasswordResponse> {
  return apiFetch<ForgotPasswordResponse>('/api/v1/auth/forgot-password', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
}

export async function verifyOtpRequest(payload: VerifyOtpPayload): Promise<VerifyOtpResponse> {
  const res = await apiFetch<VerifyOtpResponse>('/api/v1/auth/otp/verify', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
  if (res.session?.csrf_token) {
    setCsrfToken(res.session.csrf_token);
  }
  return res;
}

export async function resendOtpRequest(payload: ResendOtpPayload): Promise<ResendOtpResponse> {
  return apiFetch<ResendOtpResponse>('/api/v1/auth/otp/resend', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
}

export async function resetPasswordRequest(
  payload: ResetPasswordPayload,
): Promise<ResetPasswordResponse> {
  return apiFetch<ResetPasswordResponse>('/api/v1/auth/reset-password', {
    method: 'POST',
    body: payload,
    producerPhase: 'Phase 6',
  });
}

export async function logoutRequest(): Promise<{ status: string }> {
  try {
    return await apiFetch<{ status: string }>('/api/v1/auth/logout', {
      method: 'POST',
      producerPhase: 'Phase 6',
    });
  } finally {
    setCsrfToken(null);
  }
}
