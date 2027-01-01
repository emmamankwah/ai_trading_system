"""Protocols separating StrategyGenerator from independent StrategyEvaluator."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from app.domain.analysis import (
    FundamentalAssessmentDTO,
    MLPredictionDTO,
    TechnicalSnapshotDTO,
)
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import StrategyEvaluation, TradeProposal


class StrategyGenerator(Protocol):
    """Advisory strategy producer (NEVER sets lot_size or executes orders)."""

    strategy_id: str

    def generate(
        self,
        *,
        snapshot: TechnicalSnapshotDTO,
        tick: TickEvent,
        instrument: InstrumentDTO,
        correlation_id: UUID,
        atr_price: Decimal | None = None,
        ml_prediction: MLPredictionDTO | None = None,
        fundamental: FundamentalAssessmentDTO | None = None,
        now_utc: datetime | None = None,
    ) -> TradeProposal | None: ...


class StrategyEvaluator(Protocol):
    """Independent proposal verifier (`evaluator_id != proposal.strategy_id`)."""

    evaluator_id: str

    def evaluate(
        self,
        *,
        proposal: TradeProposal,
        snapshot: TechnicalSnapshotDTO,
        tick: TickEvent,
        instrument: InstrumentDTO,
        now_utc: datetime | None = None,
    ) -> StrategyEvaluation: ...
