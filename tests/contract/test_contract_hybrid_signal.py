"""Contract test: HybridSignalDTO links advisory trace without lot_size on TradeProposal."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.enums import Side, Timeframe
from app.domain.strategy import HybridSignalDTO, StrategyEvaluation, TradeProposal


def test_hybrid_signal_contract_and_no_lot_size_on_proposal() -> None:
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    prop = TradeProposal(
        idempotency_key="sig-1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.10809"),
        proposed_sl=Decimal("1.10659"),
        proposed_tp=Decimal("1.11109"),
        confidence=Decimal("0.79"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    assert "lot_size" not in TradeProposal.model_fields
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("1.73"),
        evaluated_at_utc=now,
    )
    sig = HybridSignalDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.79"),
        proposal=prop,
        evaluation=ev,
        risk_verdict="PENDING_HITL",
        created_at_utc=now,
    )
    restored = HybridSignalDTO.model_validate_json(sig.model_dump_json())
    assert restored.proposal is not None
    assert restored.proposal.proposal_id == prop.proposal_id
    assert restored.evaluation is not None
    assert restored.evaluation.evaluator_id != restored.proposal.strategy_id
