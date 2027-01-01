import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { IntelligencePage } from '@/pages/IntelligencePage';

function makeClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('IntelligencePage live AI engine and HITL UI', () => {
  it('renders live hybrid signal, LLM $0 budget strip, and operator HITL queue', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/v1/auth/me')) {
        return new Response(
          JSON.stringify({
            user_id: 'u1',
            username: 'operator',
            role: 'operator',
            session_expires_at_utc: '2027-01-01T00:00:00Z',
            reauth_valid_until_utc: null,
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/intelligence/status')) {
        return new Response(
          JSON.stringify({
            runtime_llm_enabled: false,
            automation_mode: 'semi_auto',
            active_strategies: ['strat_hybrid_v1'],
            evaluator_id: 'eval_regime_rr_v1',
            ml_model_name: 'eurusd_m15_dir',
            ml_model_version: 'v1.0.0',
            ml_status: 'ok',
            signals_count: 1,
            pending_approvals_count: 1,
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/telemetry/llm/budget-status')) {
        return new Response(
          JSON.stringify({
            runtime_llm_enabled: false,
            circuit_state: 'NORMAL',
            daily_spend_usd: '0.00',
            daily_cap_usd: '0.00',
            monthly_spend_usd: '0.00',
            monthly_cap_usd: '0.00',
            daily_tokens_used: 0,
            daily_token_cap: 0,
            degradation_mode: 'DETERMINISTIC_CONTINUE',
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/telemetry/llm/summary')) {
        return new Response(
          JSON.stringify({
            runtime_llm_enabled: false,
            total_calls: 0,
            cache_hits: 0,
            blocked_calls: 0,
            total_prompt_tokens: 0,
            total_completion_tokens: 0,
            total_cost_usd: '0.00',
            tier0_template_explanations: 3,
          }),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/safety/approvals')) {
        return new Response(
          JSON.stringify([
            {
              proposal_id: '11111111-1111-1111-1111-111111111111',
              correlation_id: '22222222-2222-2222-2222-222222222222',
              symbol: 'EURUSD',
              side: 'BUY',
              entry_price_ref: '1.08510',
              proposed_sl: '1.08310',
              proposed_tp: '1.08910',
              evaluation_verdict: 'PASS',
              indicative_risk: null,
              created_at_utc: '2026-10-01T12:00:00Z',
              expires_at_utc: '2026-10-01T12:01:00Z',
            },
          ]),
          { status: 200 },
        );
      }
      if (url.includes('/api/v1/signals')) {
        return new Response(
          JSON.stringify({
            items: [
              {
                correlation_id: '22222222-2222-2222-2222-222222222222',
                symbol: 'EURUSD',
                timeframe: 'M15',
                action: 'BUY',
                technical_bias: 'BULLISH',
                ml_prediction: null,
                fundamental_bias: null,
                confidence: '0.78',
                explanation: {
                  correlation_id: '22222222-2222-2222-2222-222222222222',
                  tier: 'TIER_0_TEMPLATE',
                  summary: 'BUY EURUSD M15 consensus',
                  factors: [],
                  estimated_cost_usd: '0',
                  generated_at_utc: '2026-10-01T12:00:00Z',
                },
                proposal: null,
                evaluation: {
                  evaluation_id: '33333333-3333-3333-3333-333333333333',
                  proposal_id: '11111111-1111-1111-1111-111111111111',
                  evaluator_id: 'eval_regime_rr_v1',
                  verdict: 'PASS',
                  regime_compatible: true,
                  expected_net_rr: '2.0',
                  fail_codes: [],
                  evaluated_at_utc: '2026-10-01T12:00:00Z',
                },
                risk_verdict: 'PENDING_HITL',
                rejection_codes: [],
                created_at_utc: '2026-10-01T12:00:00Z',
              },
            ],
            next_cursor: null,
          }),
          { status: 200 },
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(
      <QueryClientProvider client={makeClient()}>
        <IntelligencePage />
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText('BUY EURUSD M15 consensus')).toBeInTheDocument();
      expect(screen.getByText(/Approve \(Re-run Risk\)/i)).toBeInTheDocument();
      expect(screen.getByText('ML: v1.0.0')).toBeInTheDocument();
    });
  });
});
