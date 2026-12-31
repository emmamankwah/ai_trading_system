import { z } from 'zod';
import type { PasswordRuleResult } from '@/types/auth';

export const loginSchema = z.object({
  username: z.string().trim().min(1, 'Username or email is required').max(128, 'Identifier is too long'),
  password: z.string().min(1, 'Password is required').max(256, 'Password is too long'),
});

export type LoginFormValues = z.infer<typeof loginSchema>;
