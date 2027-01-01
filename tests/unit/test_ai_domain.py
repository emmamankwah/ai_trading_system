"""Unit tests for AI Engine domain DTOs and zone-scoped configuration."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.config import AgentRuntimeSettings
from app.domain.analysis import (
    ExplanationDTO,
    FundamentalAssessmentDTO,
    MLPredictionDTO,
    ModelMetadataDTO,
    StateSummaryDTO,
)
from app.domain.api_models import IntelligenceStatusDTO, LlmBudgetStatusDTO, LlmUsageSummaryDTO
from app.domain.enums import Side, Timeframe
from app.domain.strategy import (
    HitlApprovalDTO,
    HitlDecisionRequest,
    HitlDecisionResponseDTO,
    HybridSignalDTO,
    TradeProposal,
)


@pytest.mark.unit
def test_agent_runtime_settings_locks_runtime_llm_off() -> None:
    cfg = AgentRuntimeSettings()
    assert cfg.runtime_llm_enabled is False
    assert cfg.automation_mode == "semi_auto"
    assert cfg.daily_llm_usd_cap == Decimal("0.00")


@pytest.mark.unit
def test_ml_and_metadata_dtos_validate_bounds() -> None:
    now = datetime.now(UTC)
    meta = ModelMetadataDTO(
        model_name="eurusd_m15_dir",
        model_version="v1.0.0",
        feature_names=["ret_1", "rsi_14_norm"],
        train_start_utc=now - timedelta(days=30),
        train_end_utc=now,
        label_horizon_bars=4,
        label_threshold_bps=Decimal("8.0"),
        oos_accuracy=Decimal("0.56"),
        oos_macro_f1=Decimal("0.54"),
        oos_log_loss=Decimal("0.98"),
        artifact_sha256="a" * 64,
    )
    assert meta.status == "CANDIDATE"

    pred = MLPredictionDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        model_name=meta.model_name,
        model_version=meta.model_version,
        predicted_class="BULLISH",
        probabilities={
            "BEARISH": Decimal("0.15"),
            "NEUTRAL": Decimal("0.20"),
            "BULLISH": Decimal("0.65"),
        },
        confidence=Decimal("0.65"),
        feature_count=2,
        status="ok",
        predicted_at_utc=now,
    )
    assert pred.predicted_class == "BULLISH"
    with pytest.raises(ValidationError):
        MLPredictionDTO(
            symbol="EUR/USD",
            timeframe=Timeframe.M15,
            model_name="x",
            model_version="v1",
            predicted_class="NEUTRAL",
            confidence=Decimal("0.5"),
            feature_count=0,
            status="model_unavailable",
            predicted_at_utc=now,
        )


@pytest.mark.unit
def test_fundamental_state_summary_and_explanation_dtos() -> None:
    now = datetime.now(UTC)
    cid = uuid4()
    fa = FundamentalAssessmentDTO(
        symbol="GBPUSD",
        as_of_utc=now,
        news_blackout_active=False,
        bias_score=Decimal("0.25"),
        sentiment_label="BULLISH",
        rationale="Positive surprise differential",
        correlation_id=cid,
    )
    summary = StateSummaryDTO(
        symbol="GBPUSD",
        timeframe=Timeframe.M15,
        as_of_utc=now,
        technical_status="ok",
        trend="bullish",
        checklist_passed=4,
        checklist_total=5,
        ml_status="ok",
        ml_class="BULLISH",
        ml_confidence=Decimal("0.62"),
        fundamental_bias=fa.bias_score,
        fundamental_sentiment=fa.sentiment_label,
        news_blackout_active=False,
        active_sr_zones_count=3,
    )
    exp = ExplanationDTO(
        correlation_id=cid,
        tier="TIER_0_TEMPLATE",
        summary="Bullish consensus",
        factors=["trend=bullish"],
        generated_at_utc=now,
    )
    assert exp.estimated_cost_usd == Decimal("0")
    assert summary.checklist_passed == 4


@pytest.mark.unit
def test_hybrid_signal_hitl_and_telemetry_dtos() -> None:
    now = datetime.now(UTC)
    proposal = TradeProposal(
        idempotency_key="EURUSD:M15:2027-01-01T00:00:00Z:strat_hybrid_v1:BUY",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08500"),
        proposed_sl=Decimal("1.08300"),
        proposed_tp=Decimal("1.08900"),
        confidence=Decimal("0.70"),
        expires_at_utc=now + timedelta(seconds=60),
    )
    assert not hasattr(proposal, "lot_size")

    signal = HybridSignalDTO(
        correlation_id=proposal.correlation_id,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.70"),
        proposal=proposal,
        risk_verdict="PENDING_HITL",
    )
    approval = HitlApprovalDTO(
        proposal_id=proposal.proposal_id,
        correlation_id=proposal.correlation_id,
        symbol="EURUSD",
        side=Side.BUY,
        entry_price_ref=proposal.entry_price_ref,
        proposed_sl=proposal.proposed_sl,
        proposed_tp=proposal.proposed_tp,
        created_at_utc=now,
        expires_at_utc=proposal.expires_at_utc,
    )
    req = HitlDecisionRequest(decision="APPROVE", reason="Looks clean")
    resp = HitlDecisionResponseDTO(
        proposal_id=str(proposal.proposal_id),
        outcome="RISK_APPROVED_ORDER_CREATED",
        order_id="ord-1",
    )
    budget = LlmBudgetStatusDTO()
    usage = LlmUsageSummaryDTO()
    status = IntelligenceStatusDTO(evaluator_id="eval_regime_rr_v1")

    assert signal.action == "BUY"
    assert approval.evaluation_verdict == "PASS"
    assert req.decision == "APPROVE"
    assert resp.outcome == "RISK_APPROVED_ORDER_CREATED"
    assert budget.runtime_llm_enabled is False
    assert usage.total_cost_usd == Decimal("0.00")
    assert status.ml_status == "model_unavailable"
