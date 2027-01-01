"""Tests for TokenCostCalculator exact Decimal pricing and cache discounts."""

from __future__ import annotations

from decimal import Decimal

from app.agents.budget import ModelPricingRate, TokenCostCalculator


def test_token_cost_calculator_applies_cached_token_discount_exactly() -> None:
    rate = ModelPricingRate(
        pricing_version="2026-10",
        provider="demo",
        model="demo-small",
        input_per_1m_usd=Decimal("1.00"),
        cached_per_1m_usd=Decimal("0.10"),
        output_per_1m_usd=Decimal("2.00"),
    )
    cost = TokenCostCalculator.estimate_usd(
        rate=rate,
        prompt_tokens=1000,
        completion_tokens=200,
        cached_tokens=500,
    )
    # (500 * 1.00 + 500 * 0.10 + 200 * 2.00) / 1_000_000 = 0.000950
    assert cost == Decimal("0.000950")
