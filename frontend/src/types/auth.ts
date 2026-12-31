import type { SessionInfo } from '@/types/domain';

export type OtpPurpose = 'signup' | 'password_reset';
export type OtpDeliveryChannel = 'email' | 'local_dev_preview';

export interface LoginPayload {
  username: string;
  password: string;
}

export interface LoginResponse extends SessionInfo {
  csrf_token?: string | null;
}

export interface SignupPayload {
  username: string;
  email: string;
  full_name: string;
  password: string;
  accepted_demo_terms: boolean;
}

export interface SignupChallengeResponse {
  challenge_id: string;
  purpose: 'signup';
  masked_email: string;
  expires_in_seconds: number;
  resend_cooldown_seconds: number;
  delivery_channel?: OtpDeliveryChannel;
  dev_otp_preview: string | null;
}

export interface ForgotPasswordPayload {
  identifier: string;
}

export interface ForgotPasswordResponse {
  message: string;
  challenge_id: string;
  masked_email: string;
  expires_in_seconds: number;
  resend_cooldown_seconds: number;
  delivery_channel?: OtpDeliveryChannel;
  dev_otp_preview: string | null;
}

export interface VerifyOtpPayload {
  challenge_id: string;
  code: string;
}

export interface VerifyOtpResponse {
  verified: boolean;
  purpose: OtpPurpose;
  message: string;
  reset_token: string | null;
  session: LoginResponse | null;
}

export interface ResendOtpPayload {
  challenge_id: string;
}

export interface ResendOtpResponse {
  challenge_id: string;
  masked_email: string;
  expires_in_seconds: number;
  resend_cooldown_seconds: number;
  delivery_channel?: OtpDeliveryChannel;
  dev_otp_preview: string | null;
}

export interface ResetPasswordPayload {
  reset_token: string;
  new_password: string;
}

export interface ResetPasswordResponse {
  status: 'password_reset';
  message: string;
}

export interface OtpRouteState {
  challengeId: string;
  purpose: OtpPurpose;
  maskedEmail: string;
  expiresInSeconds: number;
  resendCooldownSeconds: number;
  deliveryChannel?: OtpDeliveryChannel;
  devOtpPreview?: string | null;
}

export interface ResetRouteState {
  mode: 'reset';
  resetToken: string;
}

export interface LoginRouteState {
  passwordResetSuccess?: boolean;
  verifiedSignup?: boolean;
  notice?: string;
}

export interface PasswordRuleResult {
  id: string;
  label: string;
  passed: boolean;
}
