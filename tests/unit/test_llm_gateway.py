"""Unit and security tests for LLMGateway fail-closed lock, budget caps, and circuit breaker."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.agents.budget import LlmBudgetPolicy, ModelPricingRate, TokenCostCalculator
from app.agents.circuit_breaker import LlmCircuitBreaker
from app.agents.llm_gateway import LlmDisabledError, LLMGateway


@pytest.mark.unit
def test_token_cost_calculator_uses_decimal_precision() -> None:
    rate = ModelPricingRate(
        pricing_version="2026-12",
        provider="test",
        model="mini",
        input_per_1m_usd=Decimal("1.00"),
        cached_per_1m_usd=Decimal("0.25"),
        output_per_1m_usd=Decimal("4.00"),
    )
    cost = TokenCostCalculator.estimate_usd(
        rate=rate, prompt_tokens=1000, cached_tokens=400, completion_tokens=250
    )
    # (600 * 1.00 + 400 * 0.25 + 250 * 4.00) / 1_000_000 = 1700 / 1_000_000
    assert cost == Decimal("0.001700")


@pytest.mark.unit
def test_circuit_breaker_trips_on_velocity_and_cap() -> None:
    now = datetime(2026, 9, 1, 12, 0, tzinfo=UTC)
    policy = LlmBudgetPolicy(
        daily_usd_cap=Decimal("2.00"),
        monthly_usd_cap=Decimal("40.00"),
        daily_token_cap=100_000,
    )
    breaker = LlmCircuitBreaker(policy)
    assert breaker.allow_call() is True
    assert breaker.record_usage(cost_usd=Decimal("0.50"), tokens=1000, now_utc=now) == "NORMAL"
    # >30% (0.60) in 10 minutes trips velocity breaker
    state = breaker.record_usage(
        cost_usd=Decimal("0.20"), tokens=500, now_utc=now + timedelta(minutes=2)
    )
    assert state == "LLM_OFFLINE_DEGRADED"
    assert breaker.allow_call() is False


@pytest.mark.security
def test_llm_gateway_blocks_calls_when_runtime_llm_disabled() -> None:
    gw = LLMGateway(runtime_llm_enabled=False)
    with pytest.raises(LlmDisabledError):
        gw.invoke_advisory(agent_id="fundamental_analyst", prompt="test")

    status = gw.budget_status()
    usage = gw.usage_summary(tier0_template_explanations=5)
    assert status.runtime_llm_enabled is False
    assert status.daily_cap_usd == Decimal("0.00")
    assert usage.blocked_calls == 1
    assert usage.total_cost_usd == Decimal("0.00")
    assert usage.tier0_template_explanations == 5
