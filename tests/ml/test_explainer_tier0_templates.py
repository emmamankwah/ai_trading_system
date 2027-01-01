"""Tests for Tier0TemplateExplainer generating zero-cost structured explanations."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from app.agents.explainer import Tier0TemplateExplainer
from app.domain.analysis import StateSummaryDTO
from app.domain.enums import Timeframe


def test_tier0_explainer_returns_zero_cost_and_blackout_notice() -> None:
    explainer = Tier0TemplateExplainer()
    summary = StateSummaryDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        technical_status="ok",
        trend="bullish",
        trend_strength="strong",
        volatility_class="normal",
        checklist_passed=4,
        checklist_total=5,
        ml_status="ok",
        ml_class="BULLISH",
        ml_confidence=Decimal("0.91"),
        fundamental_sentiment="NEUTRAL",
        fundamental_bias=Decimal("0.10"),
        news_blackout_active=True,
        active_sr_zones_count=2,
        as_of_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
    )
    exp = explainer.explain(
        correlation_id=uuid4(),
        action="HOLD",
        confidence=Decimal("0.50"),
        summary=summary,
        notes=["NFP blackout"],
        now_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
    )
    assert exp.tier == "TIER_0_TEMPLATE"
    assert exp.estimated_cost_usd == Decimal("0")
    assert "News blackout active" in exp.summary
    assert explainer.generated_count == 1
