"""Chaos test: news, rollover, and session blackouts block entries at Gate 3."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState, Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


@pytest.mark.parametrize(
    "flag",
    ["news_blackout_active", "rollover_blackout_active", "session_blocked"],
)
def test_blackout_flags_reject_entry_at_gate_3(tmp_path: Path, flag: str) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "STOP",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    engine = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    prop = TradeProposal(
        correlation_id=uuid4(),
        idempotency_key=f"blackout-{flag}",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.10809"),
        proposed_sl=Decimal("1.10659"),
        proposed_tp=Decimal("1.11109"),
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
        symbol="EURUSD",
        display_symbol="EUR/USD",
        broker_symbol="EURUSD",
        base_ccy="EUR",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10801"),
        ask=Decimal("1.10809"),
        spread_pips=Decimal("0.8"),
        ts_utc=now,
    )
    decision, token = engine.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=PortfolioManager().snapshot(now_utc=now),
        now_utc=now,
        news_blackout_active=(flag == "news_blackout_active"),
        rollover_blackout_active=(flag == "rollover_blackout_active"),
        session_blocked=(flag == "session_blocked"),
    )
    assert decision.verdict == "REJECTED"
    assert token is None
