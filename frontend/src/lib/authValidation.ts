import { z } from 'zod';
import type { PasswordRuleResult } from '@/types/auth';

export const loginSchema = z.object({
  username: z.string().trim().min(1, 'Username or email is required').max(128, 'Identifier is too long'),
  password: z.string().min(1, 'Password is required').max(256, 'Password is too long'),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const STRONG_PASSWORD_REGEX = {
  upper: /[A-Z]/,
  lower: /[a-z]/,
  digit: /\d/,
  symbol: /[^A-Za-z0-9]/,
};

const strongPasswordSchema = z
  .string()
  .min(10, 'Password must be at least 10 characters')
  .max(256, 'Password is too long')
  .refine((v) => STRONG_PASSWORD_REGEX.upper.test(v), 'Include at least one uppercase letter')
  .refine((v) => STRONG_PASSWORD_REGEX.lower.test(v), 'Include at least one lowercase letter')
  .refine((v) => STRONG_PASSWORD_REGEX.digit.test(v), 'Include at least one digit')
  .refine((v) => STRONG_PASSWORD_REGEX.symbol.test(v), 'Include at least one special character');

export const signupSchema = z
  .object({
    full_name: z.string().trim().min(2, 'Full name must be at least 2 characters').max(80, 'Full name is too long'),
    username: z
      .string()
      .trim()
      .min(3, 'Username must be at least 3 characters')
      .max(32, 'Username must be 32 characters or fewer')
      .regex(/^[a-zA-Z0-9_.-]+$/, 'Use letters, numbers, dots, underscores, or hyphens only'),
    email: z.string().trim().email('Enter a valid email address').max(128, 'Email is too long'),
    password: strongPasswordSchema,
    confirmPassword: z.string().min(1, 'Please confirm your password'),
    accepted_demo_terms: z.boolean().refine((val) => val === true, {
      message: 'You must acknowledge demo-only trading terms',
    }),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

export type SignupFormValues = z.infer<typeof signupSchema>;

export function evaluatePasswordStrength(password: string): {
  score: number;
  label: 'Empty' | 'Weak' | 'Fair' | 'Strong' | 'Hardened';
  rules: PasswordRuleResult[];
} {
  const rules: PasswordRuleResult[] = [
    { id: 'len', label: 'At least 10 characters', passed: password.length >= 10 },
    { id: 'upper', label: 'One uppercase letter (A-Z)', passed: STRONG_PASSWORD_REGEX.upper.test(password) },
    { id: 'lower', label: 'One lowercase letter (a-z)', passed: STRONG_PASSWORD_REGEX.lower.test(password) },
    { id: 'digit', label: 'One number (0-9)', passed: STRONG_PASSWORD_REGEX.digit.test(password) },
    { id: 'symbol', label: 'One special symbol (!@#$...)', passed: STRONG_PASSWORD_REGEX.symbol.test(password) },
  ];
  const score = rules.filter((r) => r.passed).length;
  if (password.length === 0) return { score: 0, label: 'Empty', rules };
  if (score <= 2) return { score, label: 'Weak', rules };
  if (score <= 3) return { score, label: 'Fair', rules };
  if (score === 4) return { score, label: 'Strong', rules };
  return { score, label: 'Hardened', rules };
}

export const forgotPasswordSchema = z.object({
  identifier: z
    .string()
    .trim()
    .min(1, 'Enter your username or email address')
    .max(128, 'Identifier is too long'),
});

export type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>;

export const resetPasswordSchema = z
  .object({
    new_password: strongPasswordSchema,
    confirmPassword: z.string().min(1, 'Please confirm your new password'),
  })
  .refine((data) => data.new_password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

export type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>;

export const otpCodeSchema = z.object({
  code: z.string().regex(/^\d{6}$/, 'Enter the complete 6-digit verification code'),
});

export type OtpCodeFormValues = z.infer<typeof otpCodeSchema>;

export function sanitizeOtpDigits(raw: string, length = 6): string {
  return raw.replace(/\D/g, '').slice(0, length);
}

export function extractFieldErrors(error: z.ZodError): Record<string, string> {
  const map: Record<string, string> = {};
  for (const issue of error.issues) {
    const key = String(issue.path[0] ?? 'form');
    if (!map[key]) {
      map[key] = issue.message;
    }
  }
  return map;
}
