"""StateSummaryBuilder assembling compact token-bounded StateSummaryDTO (zero raw bars)."""

from __future__ import annotations

from datetime import UTC, datetime

from app.domain.analysis import (
    FundamentalAssessmentDTO,
    MLPredictionDTO,
    StateSummaryDTO,
    TechnicalSnapshotDTO,
)


class StateSummaryBuilder:
    """Converts advisory snapshots into a compact scalar DTO safe for UI/LLM consumption."""

    @staticmethod
    def build(
        *,
        technical: TechnicalSnapshotDTO,
        ml_prediction: MLPredictionDTO,
        fundamental: FundamentalAssessmentDTO,
        as_of_utc: datetime | None = None,
    ) -> StateSummaryDTO:
        now = (as_of_utc or datetime.now(UTC)).astimezone(UTC)
        passed = sum(1 for item in technical.checklist if item.passed is True)
        return StateSummaryDTO(
            symbol=technical.symbol,
            timeframe=technical.timeframe,
            as_of_utc=now,
            technical_status=technical.status,
            trend=technical.trend,
            trend_strength=technical.trend_strength,
            volatility_class=technical.volatility_class,
            market_condition=technical.market_condition,
            checklist_passed=passed,
            checklist_total=len(technical.checklist),
            ml_status=ml_prediction.status,
            ml_class=ml_prediction.predicted_class,
            ml_confidence=ml_prediction.confidence,
            fundamental_bias=fundamental.bias_score,
            fundamental_sentiment=fundamental.sentiment_label,
            news_blackout_active=fundamental.news_blackout_active,
            active_sr_zones_count=len(technical.sr_zones),
        )
