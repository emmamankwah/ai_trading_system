"""Unit tests for HybridDecisionEngine consensus, conflict HOLD, and blackout HOLD."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from app.agents.technical_agent import TechnicalSignalView
from app.domain.analysis import FundamentalAssessmentDTO, MLPredictionDTO
from app.domain.enums import Timeframe
from app.strategies.hybrid_decision import HybridDecisionEngine


def _ta(bias: str = "BULLISH", conf: str = "0.80", vol_ok: bool = True) -> TechnicalSignalView:
    return TechnicalSignalView(
        symbol="EURUSD",
        status="ok",
        bias=bias,  # type: ignore[arg-type]
        confidence=Decimal(conf),
        checklist_passed=4,
        checklist_total=5,
        volatility_tradable=vol_ok,
        trend=bias.lower(),
        trend_strength="strong",
    )


@pytest.mark.unit
def test_hybrid_decision_consensus_ta_only_conflict_and_blackout() -> None:
    now = datetime.now(UTC)
    eng = HybridDecisionEngine(min_confidence=Decimal("0.55"))

    # TA-only consensus when ML unavailable
    res_ta = eng.decide(technical=_ta())
    assert res_ta.action == "BUY"

    # Strong opposing ML vetoes entry
    ml_bear = MLPredictionDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        model_name="m",
        model_version="v1",
        predicted_class="BEARISH",
        confidence=Decimal("0.72"),
        feature_count=12,
        status="ok",
        predicted_at_utc=now,
    )
    res_conflict = eng.decide(technical=_ta(), ml_prediction=ml_bear)
    assert res_conflict.action == "HOLD"
    assert "TA_ML_CONFLICT" in res_conflict.reasons

    # Active news blackout forces HOLD
    fa_blk = FundamentalAssessmentDTO(
        symbol="EURUSD",
        as_of_utc=now,
        news_blackout_active=True,
        bias_score=Decimal("0.5"),
        sentiment_label="BULLISH",
        rationale="NFP",
        correlation_id=uuid4(),
    )
    res_blk = eng.decide(technical=_ta(), fundamental=fa_blk)
    assert res_blk.action == "HOLD"
    assert "NEWS_BLACKOUT_ACTIVE" in res_blk.reasons

    # Untradable volatility forces HOLD
    res_vol = eng.decide(technical=_ta(vol_ok=False))
    assert res_vol.action == "HOLD"
