import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { LlmBudgetStrip } from '@/components/intelligence/LlmBudgetStrip';

describe('LlmBudgetStrip', () => {
  it('displays $0 Phase 1-4 lock and Tier-0 explanation count', () => {
    render(
      <LlmBudgetStrip
        budget={{
          runtime_llm_enabled: false,
          circuit_state: 'NORMAL',
          daily_spend_usd: '0.00',
          daily_cap_usd: '0.00',
          monthly_spend_usd: '0.00',
          monthly_cap_usd: '0.00',
          daily_tokens_used: 0,
          daily_token_cap: 0,
          degradation_mode: 'DETERMINISTIC_CONTINUE',
        }}
        usage={{
          runtime_llm_enabled: false,
          total_calls: 0,
          cache_hits: 0,
          blocked_calls: 0,
          total_prompt_tokens: 0,
          total_completion_tokens: 0,
          total_cost_usd: '0.00',
          tier0_template_explanations: 7,
        }}
      />,
    );
    expect(screen.getByText(/OFF \(Phase 1–4\)/)).toBeInTheDocument();
    expect(screen.getByText('7 ($0)')).toBeInTheDocument();
  });
});
