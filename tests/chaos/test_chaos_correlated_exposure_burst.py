"""Chaos test: max open positions cap blocks burst beyond configured limit."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.portfolio import PositionDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


def test_exposure_position_count_cap_blocks_fourth_position(tmp_path: Path) -> None:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "STOP",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    policy = RiskPolicy(max_open_positions=3)
    engine = DeterministicRiskEngine(policy=policy, kill_switch=ks)
    pm = PortfolioManager(execution_mode=ExecutionMode.PAPER_SIM)
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    open_pos = [
        PositionDTO(
            correlation_id=uuid4(),
            execution_mode=ExecutionMode.PAPER_SIM,
            symbol=sym,
            side=Side.BUY,
            open_lot=Decimal("0.10"),
            remaining_lot=Decimal("0.10"),
            entry_price=Decimal("1.10000"),
            current_sl=Decimal("1.09850"),
            current_tp=Decimal("1.10300"),
            opened_at_utc=now,
        )
        for sym in ("EURUSD", "GBPUSD", "AUDUSD")
    ]
    for p in open_pos:
        pm.open_position(p)

    prop = TradeProposal(
        correlation_id=uuid4(),
        idempotency_key="burst-4th",
        strategy_id="strat_hybrid_v1",
        symbol="NZDUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("0.62000"),
        proposed_sl=Decimal("0.61850"),
        proposed_tp=Decimal("0.62300"),
        confidence=Decimal("0.80"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=30),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("1.8"),
        evaluated_at_utc=now,
    )
    inst = InstrumentDTO(
        symbol="NZDUSD",
        display_symbol="NZD/USD",
        broker_symbol="NZDUSD",
        base_ccy="NZD",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.5"),
    )
    tick = TickEvent(
        symbol="NZDUSD",
        bid=Decimal("0.61992"),
        ask=Decimal("0.62000"),
        spread_pips=Decimal("0.8"),
        ts_utc=now,
    )
    decision, token = engine.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pm.snapshot(now_utc=now),
        open_positions=open_pos,
        now_utc=now,
    )
    assert decision.verdict == "REJECTED"
    assert token is None
