"""Centralized LLMGateway enforcing RUNTIME_LLM_ENABLED=false, caps, and telemetry."""

from __future__ import annotations

from typing import Literal

from app.agents.budget import LlmBudgetPolicy
from app.agents.circuit_breaker import LlmCircuitBreaker
from app.domain.api_models import LlmBudgetStatusDTO, LlmUsageSummaryDTO


class LlmDisabledError(RuntimeError):
    """Raised whenever runtime LLM execution is attempted while disabled or tripped."""


class LLMGateway:
    """Bounded advisory LLM gateway locked OFF in Phases 1-4 (zero external egress)."""

    def __init__(
        self,
        *,
        runtime_llm_enabled: Literal[False] = False,
        policy: LlmBudgetPolicy | None = None,
    ) -> None:
        self._runtime_llm_enabled: Literal[False] = runtime_llm_enabled
        self._policy = policy or LlmBudgetPolicy()
        self._breaker = LlmCircuitBreaker(self._policy)
        self._blocked_calls = 0
        self._cache_hits = 0
        self._total_calls = 0
        self._prompt_tokens = 0
        self._completion_tokens = 0

    @property
    def policy(self) -> LlmBudgetPolicy:
        return self._policy

    @property
    def breaker(self) -> LlmCircuitBreaker:
        return self._breaker

    def invoke_advisory(self, *, agent_id: str, prompt: str, max_output_tokens: int = 200) -> str:
        """Fail closed while RUNTIME_LLM_ENABLED=false or budget circuit breaker blocks calls."""
        if not self._runtime_llm_enabled:
            self._blocked_calls += 1
            raise LlmDisabledError(
                f"Runtime LLM disabled in Phases 1-4 (blocked call for agent={agent_id})"
            )
        if not self._breaker.allow_call():
            self._blocked_calls += 1
            raise LlmDisabledError(
                f"LLM budget circuit breaker blocked call for agent={agent_id}"
            )
        self._blocked_calls += 1
        raise LlmDisabledError("No runtime LLM provider configured")

    def budget_status(self) -> LlmBudgetStatusDTO:
        return LlmBudgetStatusDTO(
            runtime_llm_enabled=False,
            circuit_state=self._breaker.state,
            daily_spend_usd=self._breaker.daily_spend_usd,
            daily_cap_usd=self._policy.daily_usd_cap,
            monthly_spend_usd=self._breaker.monthly_spend_usd,
            monthly_cap_usd=self._policy.monthly_usd_cap,
            daily_tokens_used=self._breaker.daily_tokens_used,
            daily_token_cap=self._policy.daily_token_cap,
            degradation_mode=self._policy.degradation_mode,
        )

    def usage_summary(self, *, tier0_template_explanations: int = 0) -> LlmUsageSummaryDTO:
        return LlmUsageSummaryDTO(
            runtime_llm_enabled=False,
            total_calls=self._total_calls,
            cache_hits=self._cache_hits,
            blocked_calls=self._blocked_calls,
            total_prompt_tokens=self._prompt_tokens,
            total_completion_tokens=self._completion_tokens,
            total_cost_usd=self._breaker.monthly_spend_usd,
            tier0_template_explanations=tier0_template_explanations,
        )
