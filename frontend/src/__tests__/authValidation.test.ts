import { describe, expect, it } from 'vitest';
import {
  evaluatePasswordStrength,
  forgotPasswordSchema,
  loginSchema,
  otpCodeSchema,
  resetPasswordSchema,
  sanitizeOtpDigits,
  signupSchema,
} from '@/lib/authValidation';

describe('Auth validation schemas and helpers', () => {
  it('validates login credentials', () => {
    expect(loginSchema.safeParse({ username: 'op', password: 'secret' }).success).toBe(true);
    expect(loginSchema.safeParse({ username: '', password: '' }).success).toBe(false);
  });

  it('enforces strong passwords, confirmation match, and demo terms on signup', () => {
    const valid = signupSchema.safeParse({
      full_name: 'Alice Demo',
      username: 'alice_demo',
      email: 'alice@example.com',
      password: 'Strong!Password1',
      confirmPassword: 'Strong!Password1',
      accepted_demo_terms: true,
    });
    expect(valid.success).toBe(true);

    const noTerms = signupSchema.safeParse({
      full_name: 'Alice Demo',
      username: 'alice_demo',
      email: 'alice@example.com',
      password: 'Strong!Password1',
      confirmPassword: 'Strong!Password1',
      accepted_demo_terms: false,
    });
    expect(noTerms.success).toBe(false);

    const mismatch = signupSchema.safeParse({
      full_name: 'Alice Demo',
      username: 'alice_demo',
      email: 'alice@example.com',
      password: 'Strong!Password1',
      confirmPassword: 'Different!Password2',
      accepted_demo_terms: true,
    });
    expect(mismatch.success).toBe(false);
  });

  it('scores password strength accurately', () => {
    expect(evaluatePasswordStrength('').label).toBe('Empty');
    expect(evaluatePasswordStrength('abc').label).toBe('Weak');
    expect(evaluatePasswordStrength('Hardened!Pass9').label).toBe('Hardened');
    expect(evaluatePasswordStrength('Hardened!Pass9').score).toBe(5);
  });

  it('validates forgot-password, reset-password, and OTP code helpers', () => {
    expect(forgotPasswordSchema.safeParse({ identifier: 'alice@example.com' }).success).toBe(true);
    expect(forgotPasswordSchema.safeParse({ identifier: '   ' }).success).toBe(false);

    expect(
      resetPasswordSchema.safeParse({
        new_password: 'NewStrong!Pass1',
        confirmPassword: 'NewStrong!Pass1',
      }).success,
    ).toBe(true);

    expect(sanitizeOtpDigits('12a-34b 5678')).toBe('123456');
    expect(otpCodeSchema.safeParse({ code: '123456' }).success).toBe(true);
    expect(otpCodeSchema.safeParse({ code: '12345' }).success).toBe(false);
  });
});
