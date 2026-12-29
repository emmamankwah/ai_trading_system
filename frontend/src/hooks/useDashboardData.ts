import { useQuery } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import type {
  AlertItem,
  AuditEvent,
  ClosedTrade,
  HitlApproval,
  Instrument,
  KillSwitchStatus,
  Order,
  PortfolioSnapshot,
  Position,
  PriceTick,
  RearmPreflight,
  RiskDecisionSummary,
  RiskPolicyView,
  SessionInfo,
  SystemHealth,
} from '@/types/domain';

export function useSessionMe() {
  return useQuery({
    queryKey: ['session', 'me'],
    queryFn: () => apiFetch<SessionInfo>('/api/v1/auth/me', { producerPhase: 'Phase 6' }),
    staleTime: 60_000,
    retry: false,
  });
}

export function useSystemHealth() {
  return useQuery({
    queryKey: ['system', 'health'],
    queryFn: () => apiFetch<SystemHealth>('/api/v1/system/health', { producerPhase: 'Phase 1/4' }),
    staleTime: 5_000,
    refetchInterval: 30_000,
    retry: false,
  });
}

export function useKillSwitch(pollFast = false) {
  return useQuery({
    queryKey: ['safety', 'killSwitch'],
    queryFn: () =>
      apiFetch<KillSwitchStatus>('/api/v1/safety/kill-switch', { producerPhase: 'Phase 1' }),
    staleTime: 0,
    refetchInterval: pollFast ? 2_000 : 10_000,
    refetchOnWindowFocus: true,
    retry: false,
  });
}

export function useRearmPreflight(enabled: boolean) {
  return useQuery({
    queryKey: ['safety', 'preflight'],
    queryFn: () =>
      apiFetch<RearmPreflight>('/api/v1/safety/kill-switch/preflight', {
        producerPhase: 'Phase 1/4',
      }),
    enabled,
    staleTime: 0,
    refetchInterval: enabled ? 3_000 : false,
    retry: false,
  });
}

export function usePortfolio() {
  return useQuery({
    queryKey: ['portfolio'],
    queryFn: () => apiFetch<PortfolioSnapshot>('/api/v1/portfolio', { producerPhase: 'Phase 3' }),
    staleTime: 5_000,
    retry: false,
  });
}

export function useMarketPairs() {
  return useQuery({
    queryKey: ['market', 'pairs'],
    queryFn: () => apiFetch<Instrument[]>('/api/v1/market/pairs', { producerPhase: 'Phase 2' }),
    staleTime: 3_600_000,
    retry: false,
  });
}

export function useMarketPrices() {
  return useQuery({
    queryKey: ['market', 'prices'],
    queryFn: () => apiFetch<PriceTick[]>('/api/v1/market/prices', { producerPhase: 'Phase 2' }),
    staleTime: 0,
    retry: false,
  });
}

export function useHitlApprovals() {
  return useQuery({
    queryKey: ['safety', 'approvals'],
    queryFn: () => apiFetch<HitlApproval[]>('/api/v1/safety/approvals', { producerPhase: 'Phase 5' }),
    staleTime: 0,
    retry: false,
  });
}

export function useRiskPolicy() {
  return useQuery({
    queryKey: ['risk', 'policy'],
    queryFn: () => apiFetch<RiskPolicyView>('/api/v1/risk/policy', { producerPhase: 'Phase 3' }),
    staleTime: 600_000,
    retry: false,
  });
}

export function useRiskVerdicts() {
  return useQuery({
    queryKey: ['risk', 'verdicts'],
    queryFn: () =>
      apiFetch<{ items: RiskDecisionSummary[]; next_cursor: string | null }>(
        '/api/v1/risk/verdicts?limit=50',
        { producerPhase: 'Phase 3' },
      ),
    staleTime: 30_000,
    retry: false,
  });
}

export function useOpenPositions() {
  return useQuery({
    queryKey: ['trades', 'open'],
    queryFn: () => apiFetch<Position[]>('/api/v1/trades/open', { producerPhase: 'Phase 3/4' }),
    staleTime: 5_000,
    retry: false,
  });
}

export function useOrders() {
  return useQuery({
    queryKey: ['trades', 'orders'],
    queryFn: () =>
      apiFetch<{ items: Order[]; next_cursor: string | null }>('/api/v1/trades/orders?limit=50', {
        producerPhase: 'Phase 3/4',
      }),
    staleTime: 10_000,
    retry: false,
  });
}

export function useClosedTrades() {
  return useQuery({
    queryKey: ['trades', 'history'],
    queryFn: () =>
      apiFetch<{ items: ClosedTrade[]; next_cursor: string | null }>(
        '/api/v1/trades/history?limit=50',
        { producerPhase: 'Phase 3/4' },
      ),
    staleTime: 60_000,
    retry: false,
  });
}

export function useAlerts() {
  return useQuery({
    queryKey: ['alerts'],
    queryFn: () => apiFetch<AlertItem[]>('/api/v1/alerts?limit=25', { producerPhase: 'Phase 1' }),
    staleTime: 15_000,
    retry: false,
  });
}

export function useAuditEvents(correlationId?: string | null) {
  const qs = correlationId ? `?correlation_id=${encodeURIComponent(correlationId)}` : '?limit=50';
  return useQuery({
    queryKey: ['audit', 'events', correlationId ?? 'all'],
    queryFn: () =>
      apiFetch<{ items: AuditEvent[]; next_cursor: string | null }>(`/api/v1/audit/events${qs}`, {
        producerPhase: 'Phase 1',
      }),
    staleTime: 60_000,
    retry: false,
  });
}
