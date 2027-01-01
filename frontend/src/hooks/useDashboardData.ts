import { useQuery } from '@tanstack/react-query';
import { apiFetch, setCsrfToken } from '@/lib/api';
import type {
  AlertItem,
  AuditEvent,
  CalendarEvent,
  Candle,
  ClosedTrade,
  HitlApproval,
  HybridSignal,
  Instrument,
  IntelligenceStatus,
  KillSwitchStatus,
  LlmBudgetStatus,
  LlmUsageSummary,
  Order,
  PortfolioSnapshot,
  Position,
  PriceTick,
  RearmPreflight,
  RiskDecisionSummary,
  RiskPolicyView,
  SessionInfo,
  SessionState,
  SystemHealth,
  TechnicalAnalysisView,
  Timeframe,
  TradeExecutionReport,
} from '@/types/domain';

export function useSessionMe() {
  return useQuery({
    queryKey: ['session', 'me'],
    queryFn: async () => {
      const session = await apiFetch<SessionInfo>('/api/v1/auth/me', { producerPhase: 'Phase 6' });
      if (session.csrf_token) {
        setCsrfToken(session.csrf_token);
      }
      return session;
    },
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

export function useMarketSession() {
  return useQuery({
    queryKey: ['market', 'session'],
    queryFn: () =>
      apiFetch<SessionState>('/api/v1/market/session', { producerPhase: 'Phase 2' }),
    staleTime: 15_000,
    refetchInterval: 30_000,
    retry: false,
  });
}

export function useMarketCandles(symbol: string, timeframe: Timeframe, limit = 300) {
  return useQuery({
    queryKey: ['market', 'candles', symbol, timeframe, limit],
    queryFn: () =>
      apiFetch<Candle[]>(
        `/api/v1/market/candles?symbol=${encodeURIComponent(symbol)}&timeframe=${timeframe}&limit=${limit}`,
        { producerPhase: 'Phase 2' },
      ),
    staleTime: 30_000,
    retry: false,
  });
}

export function useMarketAnalysis(symbol: string, timeframe: Timeframe) {
  return useQuery({
    queryKey: ['market', 'analysis', symbol, timeframe],
    queryFn: () =>
      apiFetch<TechnicalAnalysisView>(
        `/api/v1/market/analysis/${encodeURIComponent(symbol)}?timeframe=${timeframe}`,
        { producerPhase: 'Phase 2' },
      ),
    staleTime: 30_000,
    retry: false,
  });
}

export function useCalendarEvents() {
  return useQuery({
    queryKey: ['calendar', 'events'],
    queryFn: () =>
      apiFetch<CalendarEvent[]>('/api/v1/calendar/events', { producerPhase: 'Phase 2' }),
    staleTime: 60_000,
    retry: false,
  });
}

export function useSignals(limit = 50) {
  return useQuery({
    queryKey: ['intelligence', 'signals', limit],
    queryFn: () =>
      apiFetch<{ items: HybridSignal[]; next_cursor: string | null }>(
        `/api/v1/signals?limit=${limit}`,
        { producerPhase: 'Phase 5' },
      ),
    staleTime: 10_000,
    refetchInterval: 15_000,
    retry: false,
  });
}

export function useSignalDetail(correlationId: string | null) {
  return useQuery({
    queryKey: ['intelligence', 'signal', correlationId],
    queryFn: () =>
      apiFetch<HybridSignal>(`/api/v1/signals/${encodeURIComponent(correlationId ?? '')}`, {
        producerPhase: 'Phase 5',
      }),
    enabled: Boolean(correlationId),
    retry: false,
  });
}

export function useIntelligenceStatus() {
  return useQuery({
    queryKey: ['intelligence', 'status'],
    queryFn: () =>
      apiFetch<IntelligenceStatus>('/api/v1/intelligence/status', { producerPhase: 'Phase 5' }),
    staleTime: 15_000,
    refetchInterval: 30_000,
    retry: false,
  });
}

export function useLlmBudgetStatus() {
  return useQuery({
    queryKey: ['telemetry', 'llm', 'budget'],
    queryFn: () =>
      apiFetch<LlmBudgetStatus>('/api/v1/telemetry/llm/budget-status', {
        producerPhase: 'Phase 5',
      }),
    staleTime: 30_000,
    retry: false,
  });
}

export function useLlmUsageSummary() {
  return useQuery({
    queryKey: ['telemetry', 'llm', 'summary'],
    queryFn: () =>
      apiFetch<LlmUsageSummary>('/api/v1/telemetry/llm/summary', { producerPhase: 'Phase 5' }),
    staleTime: 30_000,
    retry: false,
  });
}

export function useTradeReports(limit = 50) {
  return useQuery({
    queryKey: ['trades', 'reports', limit],
    queryFn: () =>
      apiFetch<{ items: TradeExecutionReport[]; next_cursor: string | null }>(
        `/api/v1/trades/reports?limit=${limit}`,
        { producerPhase: 'Phase 3/5' },
      ),
    staleTime: 15_000,
    retry: false,
  });
}

export function useLatestTradeReport() {
  return useQuery({
    queryKey: ['trades', 'reports', 'latest'],
    queryFn: () =>
      apiFetch<TradeExecutionReport>('/api/v1/trades/reports/latest', {
        producerPhase: 'Phase 3/5',
      }),
    staleTime: 15_000,
    retry: false,
  });
}

export function useTradeReportDetail(correlationId: string | null) {
  return useQuery({
    queryKey: ['trades', 'reports', 'detail', correlationId],
    queryFn: () =>
      apiFetch<TradeExecutionReport>(
        `/api/v1/trades/reports/${encodeURIComponent(correlationId ?? '')}`,
        { producerPhase: 'Phase 3/5' },
      ),
    enabled: Boolean(correlationId),
    retry: false,
  });
}
