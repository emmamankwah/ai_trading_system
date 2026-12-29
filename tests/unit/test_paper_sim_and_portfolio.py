"""Unit and security tests for PaperSimulatorAdapter, PortfolioManager, and BacktestRunner."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.backtesting.runner import BacktestRunner
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, OrderStatus, Side, Timeframe
from app.domain.execution import OrderRequest
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.portfolio import PositionDTO
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.execution.paper_sim import PaperSimulatorAdapter
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


@pytest.mark.security
def test_paper_sim_enforces_signature_expiry_and_replay(tmp_path: Path) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    audit = InMemoryAuditLog()
    ks = KillSwitchController(sentinel_path=tmp_path / "LOCK", audit_log=audit)
    ks.rearm(
        actor_id="op",
        note="Verified clean test environment for paper sim.",
        phrase=REQUIRED_REARM_PHRASE,
    )
    eng = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    sim = PaperSimulatorAdapter(public_key=eng.public_key, kill_switch=ks)

    inst = InstrumentDTO(
        symbol="EURUSD",
        display_symbol="EUR/USD",
        broker_symbol="EURUSD",
        base_ccy="EUR",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    pm = PortfolioManager(initial_balance=Decimal("10000"))
    prop = TradeProposal(
        idempotency_key="sim-1",
        strategy_id="strat_a",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.1001"),
        proposed_sl=Decimal("1.0981"),
        proposed_tp=Decimal("1.1041"),
        confidence=Decimal("0.8"),
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_b",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    dec, tok = eng.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pm.snapshot(now_utc=now),
        now_utc=now,
    )
    assert dec.verdict == "APPROVED" and tok is not None

    req = OrderRequest(
        client_order_id="cid-1",
        risk_decision_id=dec.decision_id,
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        volume_lots=tok.approved_volume_lots,
        entry_ref_price=tok.entry_ref_price,
        stop_loss=tok.stop_loss,
        take_profit=tok.take_profit,
        max_slippage_pips=tok.max_slippage_pips,
        approval_token_id=tok.token_id,
    )

    # First submission succeeds
    order, fill = sim.submit_order(request=req, token=tok, now_utc=now)
    assert order.status == OrderStatus.FILLED
    assert fill is not None

    # Replay rejected
    replay_order, replay_fill = sim.submit_order(
        request=req.model_copy(update={"order_id": uuid4(), "client_order_id": "cid-2"}),
        token=tok,
        now_utc=now,
    )
    assert replay_order.status == OrderStatus.GATEWAY_REJECTED
    assert replay_fill is None

    # Expired token rejected
    exp_order, exp_fill = sim.submit_order(
        request=req.model_copy(update={"order_id": uuid4(), "client_order_id": "cid-3"}),
        token=tok,
        now_utc=now + timedelta(seconds=10),
    )
    assert exp_order.status == OrderStatus.EXPIRED
    assert exp_fill is None


@pytest.mark.unit
def test_portfolio_manager_and_backtest_summary() -> None:
    pm = PortfolioManager(initial_balance=Decimal("10000"))
    pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.1000"),
        current_sl=Decimal("1.0980"),
        current_tp=Decimal("1.1040"),
    )
    pm.open_position(pos)
    assert pm.snapshot().open_positions_count == 1

    gross = pm.compute_gross_pnl(
        side=Side.BUY,
        entry_price=Decimal("1.1000"),
        exit_price=Decimal("1.1020"),
        lots=Decimal("0.10"),
        contract_size=Decimal("100000"),
    )
    closed = pm.close_position(
        pos.position_id,
        exit_price=Decimal("1.1020"),
        gross_pnl=gross,
        commission=Decimal("0.70"),
    )
    assert closed.net_pnl == Decimal("19.30")
    assert pm.snapshot().balance == Decimal("10019.30")

    summary = BacktestRunner.summarize(pm.list_closed_trades())
    assert summary.trades_count == 1
    assert summary.win_rate_pct == Decimal("100")
    assert summary.net_pnl == Decimal("19.30")
