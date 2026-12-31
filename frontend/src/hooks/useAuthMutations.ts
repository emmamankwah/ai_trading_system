import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  forgotPasswordRequest,
  loginRequest,
  logoutRequest,
  resendOtpRequest,
  resetPasswordRequest,
  signupRequest,
  verifyOtpRequest,
} from '@/lib/authApi';

export function useLoginMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: loginRequest,
    onSuccess: (session) => {
      queryClient.setQueryData(['session', 'me'], session);
    },
  });
}

export function useSignupMutation() {
  return useMutation({
    mutationFn: signupRequest,
  });
}

export function useForgotPasswordMutation() {
  return useMutation({
    mutationFn: forgotPasswordRequest,
  });
}

export function useVerifyOtpMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: verifyOtpRequest,
    onSuccess: (data) => {
      if (data.session) {
        queryClient.setQueryData(['session', 'me'], data.session);
      }
    },
  });
}

export function useResendOtpMutation() {
  return useMutation({
    mutationFn: resendOtpRequest,
  });
}

export function useResetPasswordMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: resetPasswordRequest,
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ['session', 'me'] });
    },
  });
}

export function useLogoutMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: logoutRequest,
    onSettled: () => {
      queryClient.removeQueries({ queryKey: ['session', 'me'] });
    },
  });
}
