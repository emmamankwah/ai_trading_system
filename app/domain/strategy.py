"""Advisory strategy proposal and independent evaluation DTOs (Trust Zone 2).

By architectural invariant, `TradeProposal` intentionally has NO `lot_size` field.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.analysis import ExplanationDTO, FundamentalAssessmentDTO, MLPredictionDTO
from app.domain.enums import Side, Timeframe

HybridDecisionAction = Literal["BUY", "SELL", "HOLD"]


class TradeProposal(BaseModel):
    """Unsigned advisory trade proposal emitted by StrategyGenerator."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID = Field(default_factory=uuid4)
    idempotency_key: str
    strategy_id: str
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    side: Side
    entry_price_ref: Decimal = Field(gt=0)
    proposed_sl: Decimal = Field(gt=0)
    proposed_tp: Decimal = Field(gt=0)
    confidence: Decimal = Field(ge=0, le=1)
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at_utc: datetime


class StrategyEvaluation(BaseModel):
    """Independent StrategyEvaluator verdict (`evaluator_id != strategy_id`)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    evaluation_id: UUID = Field(default_factory=uuid4)
    proposal_id: UUID
    evaluator_id: str
    verdict: Literal["PASS", "FAIL"]
    regime_compatible: bool
    expected_net_rr: Decimal
    fail_codes: list[str] = Field(default_factory=list)
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class HybridSignalDTO(BaseModel):
    """End-to-end advisory signal linking TA, FA, ML, proposal, evaluation, and verdict."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    correlation_id: UUID = Field(default_factory=uuid4)
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    action: HybridDecisionAction
    technical_bias: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    ml_prediction: MLPredictionDTO | None = None
    fundamental_bias: FundamentalAssessmentDTO | None = None
    confidence: Decimal = Field(ge=0, le=1)
    explanation: ExplanationDTO | None = None
    proposal: TradeProposal | None = None
    evaluation: StrategyEvaluation | None = None
    risk_verdict: Literal["APPROVED", "REJECTED", "PENDING_HITL"] | None = None
    rejection_codes: list[str] = Field(default_factory=list)
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class HitlApprovalDTO(BaseModel):
    """Pending operator approval record matching `frontend/src/types/domain.ts`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal_id: UUID
    correlation_id: UUID
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    side: Side
    entry_price_ref: Decimal = Field(gt=0)
    proposed_sl: Decimal = Field(gt=0)
    proposed_tp: Decimal = Field(gt=0)
    evaluation_verdict: Literal["PASS"] = "PASS"
    indicative_risk: list[dict[str, object]] | None = None
    created_at_utc: datetime
    expires_at_utc: datetime


class HitlDecisionRequest(BaseModel):
    """Operator decision on a pending DEMO SEMI-AUTO trade proposal."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: Literal["APPROVE", "REJECT"]
    reason: str | None = Field(default=None, max_length=256)


class HitlDecisionResponseDTO(BaseModel):
    """Result of operator HITL decision (matching frontend HitlDecisionResponseSchema)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal_id: str
    outcome: Literal[
        "RISK_APPROVED_ORDER_CREATED",
        "RISK_REJECTED",
        "PROPOSAL_EXPIRED",
        "REJECTED_BY_OPERATOR",
        "KILL_SWITCH_ACTIVE",
    ]
    order_id: str | None = None
    rejection_codes: list[str] = Field(default_factory=list)
