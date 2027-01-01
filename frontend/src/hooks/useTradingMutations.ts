import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import type { HitlDecisionResponse } from '@/types/domain';

export function useHitlDecisionMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: {
      proposalId: string;
      decision: 'APPROVE' | 'REJECT';
      reason?: string;
    }) =>
      apiFetch<HitlDecisionResponse>(
        `/api/v1/safety/approvals/${encodeURIComponent(vars.proposalId)}/decision`,
        {
          method: 'POST',
          body: { decision: vars.decision, reason: vars.reason },
          producerPhase: 'Phase 5',
        },
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['safety', 'approvals'] });
      void qc.invalidateQueries({ queryKey: ['intelligence', 'signals'] });
      void qc.invalidateQueries({ queryKey: ['trades'] });
      void qc.invalidateQueries({ queryKey: ['portfolio'] });
      void qc.invalidateQueries({ queryKey: ['risk', 'verdicts'] });
    },
  });
}

export function useClosePositionMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (positionId: string) =>
      apiFetch<{ order: unknown; trade: unknown }>(
        `/api/v1/trades/open/${encodeURIComponent(positionId)}/close`,
        {
          method: 'POST',
          producerPhase: 'Phase 4',
        },
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['trades'] });
      void qc.invalidateQueries({ queryKey: ['portfolio'] });
      void qc.invalidateQueries({ queryKey: ['audit', 'events'] });
    },
  });
}

export function useAckAlertMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (alertId: string) =>
      apiFetch<unknown>(`/api/v1/alerts/${encodeURIComponent(alertId)}/ack`, {
        method: 'POST',
        producerPhase: 'Phase 1',
      }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['alerts'] });
    },
  });
}
