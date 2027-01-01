"""Tier-0 deterministic template explainer generating human-readable rationales at $0."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.domain.analysis import ExplanationDTO, StateSummaryDTO


class Tier0TemplateExplainer:
    """Deterministic zero-token explanation builder (default across Phases 1-4)."""

    def __init__(self) -> None:
        self._count = 0

    @property
    def generated_count(self) -> int:
        return self._count

    def explain(
        self,
        *,
        correlation_id: UUID,
        action: Literal["BUY", "SELL", "HOLD"],
        confidence: Decimal,
        summary: StateSummaryDTO,
        notes: list[str] | None = None,
        now_utc: datetime | None = None,
    ) -> ExplanationDTO:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        factors: list[str] = [
            f"technical={summary.technical_status} trend={summary.trend or 'none'} "
            f"({summary.trend_strength or 'unknown'})",
            f"checklist={summary.checklist_passed}/{summary.checklist_total}",
            f"volatility={summary.volatility_class or 'unknown'}",
            f"ml={summary.ml_class} ({summary.ml_status}, conf={summary.ml_confidence:.2f})",
            f"fundamental={summary.fundamental_sentiment} "
            f"(bias={summary.fundamental_bias:.2f}, blackout={summary.news_blackout_active})",
        ]
        if notes:
            factors.extend(notes)

        headline = (
            f"{action} {summary.symbol} {summary.timeframe.value} "
            f"(confidence={confidence:.2f}) — TA trend={summary.trend or 'n/a'}, "
            f"ML={summary.ml_class}, FA={summary.fundamental_sentiment}."
        )
        if summary.news_blackout_active:
            headline += " News blackout active: new entries blocked."

        self._count += 1
        return ExplanationDTO(
            correlation_id=correlation_id,
            tier="TIER_0_TEMPLATE",
            summary=headline,
            factors=factors,
            estimated_cost_usd=Decimal("0"),
            generated_at_utc=now,
        )
