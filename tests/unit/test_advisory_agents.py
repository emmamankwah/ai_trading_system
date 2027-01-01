"""Unit tests for Technical, Fundamental, ML, StateSummary, and Tier0Explainer agents."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.agents.explainer import Tier0TemplateExplainer
from app.agents.fundamental_agent import DeterministicFundamentalAgent
from app.agents.ml_agent import MLAdvisoryAgent
from app.agents.state_summary import StateSummaryBuilder
from app.agents.technical_agent import TechnicalAnalysisAgent
from app.domain.analysis import TechnicalChecklistItem, TechnicalSnapshotDTO
from app.domain.enums import Timeframe
from app.domain.market import EconomicEventDTO
from app.market_data.calendar import EconomicCalendarGuard


@pytest.mark.unit
def test_advisory_agents_end_to_end_scalar_pipeline() -> None:
    now = datetime(2026, 9, 10, 14, 0, tzinfo=UTC)
    snap = TechnicalSnapshotDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        status="ok",
        bars_available=250,
        bars_required=200,
        analyzer_version="phase2-v1",
        trend="bullish",
        trend_strength="strong",
        volatility_class="normal",
        market_condition="strong_bullish",
        checklist=[
            TechnicalChecklistItem(key="ema_20_above_50", passed=True, label="EMA 20>50"),
            TechnicalChecklistItem(key="close_above_ema_200", passed=True, label="C>EMA200"),
            TechnicalChecklistItem(key="rsi_neutral_zone", passed=True, label="RSI"),
            TechnicalChecklistItem(key="macd_bullish_hist", passed=True, label="MACD"),
            TechnicalChecklistItem(key="volatility_tradable", passed=True, label="Vol"),
        ],
    )
    ta_view = TechnicalAnalysisAgent().assess(snap)
    assert ta_view.bias == "BULLISH"
    assert ta_view.confidence >= Decimal("0.80")

    guard = EconomicCalendarGuard()
    guard.add_event(
        EconomicEventDTO(
            event_id="ev-eur-1",
            provider="test",
            currency="EUR",
            category="MACRO_T2",
            impact="HIGH",
            title="German CPI",
            scheduled_time_utc=now - timedelta(hours=2),
            released_time_utc=now - timedelta(hours=2),
            ingested_at_utc=now - timedelta(hours=2),
            actual="2.5%",
            forecast="2.1%",
        )
    )
    fa = DeterministicFundamentalAgent(guard).assess("EURUSD", as_of_utc=now)
    assert fa.sentiment_label == "BULLISH"
    assert fa.news_blackout_active is False

    # Future event inside blackout window blocks entries
    guard.add_event(
        EconomicEventDTO(
            event_id="ev-usd-cb",
            provider="test",
            currency="USD",
            category="CENTRAL_BANK",
            impact="HIGH",
            title="FOMC Rate Decision",
            scheduled_time_utc=now + timedelta(minutes=10),
            ingested_at_utc=now - timedelta(days=1),
        )
    )
    fa_blocked = DeterministicFundamentalAgent(guard).assess("EURUSD", as_of_utc=now)
    assert fa_blocked.news_blackout_active is True

    ml_pred = MLAdvisoryAgent().assess("EURUSD", Timeframe.M15, [], now_utc=now)
    assert ml_pred.status == "model_unavailable"

    summary = StateSummaryBuilder.build(
        technical=snap, ml_prediction=ml_pred, fundamental=fa_blocked, as_of_utc=now
    )
    assert summary.checklist_passed == 5
    assert summary.news_blackout_active is True

    explainer = Tier0TemplateExplainer()
    exp = explainer.explain(
        correlation_id=fa.correlation_id,
        action="HOLD",
        confidence=ta_view.confidence,
        summary=summary,
        now_utc=now,
    )
    assert exp.tier == "TIER_0_TEMPLATE"
    assert exp.estimated_cost_usd == Decimal("0")
    assert "News blackout active" in exp.summary
    assert explainer.generated_count == 1
