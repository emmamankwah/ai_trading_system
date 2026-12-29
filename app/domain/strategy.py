"""Advisory strategy proposal and independent evaluation DTOs (Trust Zone 2).

By architectural invariant, `TradeProposal` intentionally has NO `lot_size` field.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import Side, Timeframe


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
