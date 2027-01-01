"""LLM budget policy and versioned Decimal token cost calculator (Token Manager)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class ModelPricingRate:
    """Versioned pricing rate card per 1M tokens (USD)."""

    pricing_version: str
    provider: str
    model: str
    input_per_1m_usd: Decimal
    cached_per_1m_usd: Decimal
    output_per_1m_usd: Decimal


@dataclass(frozen=True)
class LlmBudgetPolicy:
    """Hierarchical spend and token caps (Phases 1-4 default = $0.00)."""

    daily_usd_cap: Decimal = Decimal("0.00")
    monthly_usd_cap: Decimal = Decimal("0.00")
    daily_token_cap: int = 0
    max_input_tokens: int = 1500
    max_output_tokens: int = 250
    velocity_window_minutes: int = 10
    velocity_pct_threshold: Decimal = Decimal("0.30")
    degradation_mode: Literal["DETERMINISTIC_CONTINUE", "STRICT_HOLD"] = "DETERMINISTIC_CONTINUE"


class TokenCostCalculator:
    """Pure Decimal token cost calculator preventing floating-point drift."""

    _MILLION = Decimal("1000000")

    @classmethod
    def estimate_usd(
        cls,
        *,
        rate: ModelPricingRate,
        prompt_tokens: int,
        completion_tokens: int,
        cached_tokens: int = 0,
    ) -> Decimal:
        billable_prompt = max(0, prompt_tokens - max(0, cached_tokens))
        cost = (
            (Decimal(billable_prompt) * rate.input_per_1m_usd)
            + (Decimal(max(0, cached_tokens)) * rate.cached_per_1m_usd)
            + (Decimal(max(0, completion_tokens)) * rate.output_per_1m_usd)
        ) / cls._MILLION
        return cost.quantize(Decimal("0.000001"))
