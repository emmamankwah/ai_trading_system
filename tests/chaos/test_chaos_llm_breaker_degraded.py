"""Chaos test: LLM circuit breaker degrades cleanly while spend cap prevents calls."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.agents.budget import LlmBudgetPolicy
from app.agents.circuit_breaker import LlmCircuitBreaker


def test_zero_budget_policy_never_allows_runtime_llm_call() -> None:
    breaker = LlmCircuitBreaker(
        LlmBudgetPolicy(
            daily_usd_cap=Decimal("0.00"),
            monthly_usd_cap=Decimal("0.00"),
            daily_token_cap=0,
        )
    )
    assert breaker.allow_call() is False


def test_velocity_breach_transitions_directly_to_offline_degraded() -> None:
    breaker = LlmCircuitBreaker(
        LlmBudgetPolicy(
            daily_usd_cap=Decimal("10.00"),
            monthly_usd_cap=Decimal("100.00"),
            daily_token_cap=100000,
            velocity_window_minutes=5,
            velocity_pct_threshold=Decimal("0.20"),
        )
    )
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    assert breaker.allow_call() is True
    state = breaker.record_usage(cost_usd=Decimal("3.00"), tokens=5000, now_utc=now)
    assert state == "LLM_OFFLINE_DEGRADED"
    assert breaker.allow_call() is False
