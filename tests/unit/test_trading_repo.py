"""Unit tests for InMemoryTradingRepository full trade lifecycle persistence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.db.trading_repo import InMemoryTradingRepository
from app.domain.enums import ExecutionMode, OrderStatus, Side, Timeframe
from app.domain.execution import OrderDTO, OrderFill
from app.domain.portfolio import PortfolioSnapshotDTO, PositionDTO, RiskDecisionDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal


@pytest.mark.unit
def test_in_memory_trading_repo_records_full_lifecycle() -> None:
    now = datetime.now(UTC)
    repo = InMemoryTradingRepository()
    prop = TradeProposal(
        idempotency_key="repo-1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.75"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    dec = RiskDecisionDTO(
        proposal_id=prop.proposal_id,
        evaluation_id=ev.evaluation_id,
        correlation_id=prop.correlation_id,
        symbol="EURUSD",
        side=Side.BUY,
        verdict="APPROVED",
        approved_lot_size=Decimal("0.24"),
        policy_version_id="v1",
    )
    order = OrderDTO(
        order_id=uuid4(),
        client_order_id="AIFX-1",
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        volume_lots=Decimal("0.24"),
        status=OrderStatus.FILLED,
        updated_at_utc=now,
    )
    fill = OrderFill(
        order_id=order.order_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        broker_deal_ticket="D1",
        fill_price=Decimal("1.08510"),
        fill_lot=Decimal("0.24"),
    )
    pos = PositionDTO(
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.24"),
        remaining_lot=Decimal("0.24"),
        entry_price=Decimal("1.08510"),
        current_sl=Decimal("1.08310"),
        current_tp=Decimal("1.08910"),
    )
    snap = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10000"),
        equity=Decimal("10000"),
        margin_used=Decimal("240"),
        free_margin=Decimal("9760"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("10000"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=1,
    )
    repo.record_proposal(prop)
    repo.record_evaluation(ev)
    repo.record_risk_decision(dec)
    repo.record_order(order)
    repo.record_fill(fill)
    repo.record_position(pos)
    repo.record_portfolio_snapshot(snap)

    assert len(repo.proposals) == 1
    assert len(repo.evaluations) == 1
    assert len(repo.decisions) == 1
    assert len(repo.orders) == 1
    assert len(repo.fills) == 1
    assert len(repo.positions) == 1
    assert len(repo.snapshots) == 1
