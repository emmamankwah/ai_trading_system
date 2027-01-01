"""Unit tests for PendingApprovalQueue expiry pruning and operator resolution."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Side, Timeframe
from app.domain.strategy import HybridSignalDTO, StrategyEvaluation, TradeProposal
from app.execution.approvals import PendingApprovalQueue


@pytest.mark.unit
def test_pending_approval_queue_enqueues_prunes_and_pops() -> None:
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
    prop = TradeProposal(
        idempotency_key="k1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08500"),
        proposed_sl=Decimal("1.08300"),
        proposed_tp=Decimal("1.08900"),
        confidence=Decimal("0.75"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("1.8"),
    )
    sig = HybridSignalDTO(
        correlation_id=prop.correlation_id,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.75"),
        proposal=prop,
        evaluation=ev,
        risk_verdict="PENDING_HITL",
    )

    q = PendingApprovalQueue()
    dto = q.enqueue(proposal=prop, evaluation=ev, signal=sig)
    assert dto.proposal_id == prop.proposal_id
    assert len(q.list_active(now_utc=now)) == 1
    assert len(q.list_active(now_utc=now + timedelta(seconds=61))) == 0

    q.enqueue(proposal=prop, evaluation=ev, signal=sig)
    popped = q.pop(prop.proposal_id)
    assert popped is not None
    assert q.count == 0
