"""Unit tests for PostgresTradingRepository ORM mapping and exact Decimal fidelity."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.db.trading_repo import PostgresTradingRepository
from app.domain.enums import ExecutionMode, OrderStatus, Side, Timeframe
from app.domain.execution import OrderDTO, OrderFill
from app.domain.portfolio import PortfolioSnapshotDTO, PositionDTO, RiskDecisionDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal


@pytest.mark.unit
def test_postgres_trading_repo_orm_mappers_preserve_decimals() -> None:
    now = datetime.now(UTC)
    prop = TradeProposal(
        idempotency_key="orm-1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08512"),
        proposed_sl=Decimal("1.08312"),
        proposed_tp=Decimal("1.08912"),
        confidence=Decimal("0.77"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    p_orm = PostgresTradingRepository.to_proposal_orm(prop)
    assert p_orm.entry_price_ref == Decimal("1.08512")
    assert not hasattr(p_orm, "lot_size")

    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("1.95"),
    )
    ev_orm = PostgresTradingRepository.to_evaluation_orm(ev)
    assert ev_orm.verdict == "PASS"

    dec = RiskDecisionDTO(
        proposal_id=prop.proposal_id,
        evaluation_id=ev.evaluation_id,
        correlation_id=prop.correlation_id,
        symbol="EURUSD",
        side=Side.BUY,
        verdict="APPROVED",
        approved_lot_size=Decimal("0.24"),
        policy_version_id="policy_v1_demo_default",
    )
    dec_orm = PostgresTradingRepository.to_risk_decision_orm(dec)
    assert dec_orm.approved_lot_size == Decimal("0.24")

    order = OrderDTO(
        order_id=uuid4(),
        client_order_id="AIFX-ORM",
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        volume_lots=Decimal("0.24"),
        status=OrderStatus.FILLED,
        updated_at_utc=now,
    )
    o_orm = PostgresTradingRepository.to_order_orm(order, risk_decision_id=dec.decision_id)
    assert o_orm.risk_decision_id == str(dec.decision_id)

    fill = OrderFill(
        order_id=order.order_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        broker_deal_ticket="ORM-D1",
        fill_price=Decimal("1.08512"),
        fill_lot=Decimal("0.24"),
        commission=Decimal("1.68"),
    )
    f_orm = PostgresTradingRepository.to_fill_orm(fill)
    assert f_orm.commission == Decimal("1.68")

    pos = PositionDTO(
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.24"),
        remaining_lot=Decimal("0.24"),
        entry_price=Decimal("1.08512"),
        current_sl=Decimal("1.08312"),
        current_tp=Decimal("1.08912"),
    )
    pos_orm = PostgresTradingRepository.to_position_orm(pos, opening_order_id=order.order_id)
    assert pos_orm.open_lot == Decimal("0.24")

    snap = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10000.00"),
        equity=Decimal("10000.00"),
        margin_used=Decimal("240.00"),
        free_margin=Decimal("9760.00"),
        floating_pnl=Decimal("0.00"),
        daily_pnl=Decimal("0.00"),
        daily_start_equity=Decimal("10000.00"),
        peak_equity=Decimal("10000.00"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=1,
    )
    s_orm = PostgresTradingRepository.to_portfolio_snapshot_orm(snap, snapshot_id=uuid4())
    assert s_orm.balance == Decimal("10000.00")
