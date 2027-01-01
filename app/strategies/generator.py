"""HybridStrategyGenerator emitting unsigned TradeProposal DTOs (strictly NO lot_size)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from app.agents.technical_agent import TechnicalAnalysisAgent
from app.domain.analysis import (
    FundamentalAssessmentDTO,
    MLPredictionDTO,
    TechnicalSnapshotDTO,
)
from app.domain.enums import Side
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import TradeProposal
from app.strategies.geometry import compute_sl_tp
from app.strategies.hybrid_decision import HybridDecisionEngine, HybridDecisionResult


class HybridStrategyGenerator:
    """Trust Zone 2 proposal producer — NEVER computes lot_size or executes orders."""

    strategy_id: str = "strat_hybrid_v1"

    def __init__(
        self,
        *,
        decision_engine: HybridDecisionEngine | None = None,
        technical_agent: TechnicalAnalysisAgent | None = None,
        proposal_ttl_seconds: int = 60,
        sl_atr_mult: Decimal = Decimal("1.5"),
        tp_atr_mult: Decimal = Decimal("3.0"),
        min_sl_pips: Decimal = Decimal("15.0"),
        max_sl_pips: Decimal = Decimal("100.0"),
    ) -> None:
        self._decision_engine = decision_engine or HybridDecisionEngine()
        self._ta_agent = technical_agent or TechnicalAnalysisAgent()
        self._ttl_seconds = proposal_ttl_seconds
        self._sl_atr_mult = sl_atr_mult
        self._tp_atr_mult = tp_atr_mult
        self._min_sl_pips = min_sl_pips
        self._max_sl_pips = max_sl_pips

    def evaluate_decision(
        self,
        *,
        snapshot: TechnicalSnapshotDTO,
        ml_prediction: MLPredictionDTO | None = None,
        fundamental: FundamentalAssessmentDTO | None = None,
    ) -> HybridDecisionResult:
        ta_view = self._ta_agent.assess(snapshot)
        return self._decision_engine.decide(
            technical=ta_view,
            ml_prediction=ml_prediction,
            fundamental=fundamental,
        )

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
    ) -> TradeProposal | None:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        decision = self.evaluate_decision(
            snapshot=snapshot,
            ml_prediction=ml_prediction,
            fundamental=fundamental,
        )
        if decision.action == "HOLD":
            return None

        side = Side.BUY if decision.action == "BUY" else Side.SELL
        entry_ref = tick.ask if side == Side.BUY else tick.bid
        sl, tp = compute_sl_tp(
            side=side,
            entry_price=entry_ref,
            instrument=instrument,
            atr_price=atr_price,
            sr_zones=snapshot.sr_zones,
            sl_atr_mult=self._sl_atr_mult,
            tp_atr_mult=self._tp_atr_mult,
            min_sl_pips=self._min_sl_pips,
            max_sl_pips=self._max_sl_pips,
        )
        candle_ts = (snapshot.candle_open_time_utc or now).astimezone(UTC).isoformat()
        idem_key = (
            f"{instrument.symbol}:{snapshot.timeframe.value}:"
            f"{candle_ts}:{self.strategy_id}:{side.value}"
        )
        return TradeProposal(
            correlation_id=correlation_id,
            idempotency_key=idem_key,
            strategy_id=self.strategy_id,
            symbol=instrument.symbol,
            timeframe=snapshot.timeframe,
            side=side,
            entry_price_ref=entry_ref,
            proposed_sl=sl,
            proposed_tp=tp,
            confidence=decision.confidence,
            created_at_utc=now,
            expires_at_utc=now + timedelta(seconds=self._ttl_seconds),
        )
