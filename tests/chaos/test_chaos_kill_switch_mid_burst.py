"""Chaos test: tripping kill switch mid-burst immediately halts subsequent evaluations."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState, Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


def _inst() -> InstrumentDTO:
    return InstrumentDTO(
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


def test_kill_switch_trip_halts_remaining_proposals_in_burst(tmp_path: Path) -> None:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "STOP",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    engine = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    pm = PortfolioManager()
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10801"),
        ask=Decimal("1.10809"),
        spread_pips=Decimal("0.8"),
        ts_utc=now,
    )
    ks.trip(
        target_state=KillSwitchState.HALT_NEW_ENTRIES,
        actor_id="chaos_test",
        trigger_source="operator",
        reason="mid-burst halt",
    )
    for idx in range(5):
        prop = TradeProposal(
            correlation_id=uuid4(),
            idempotency_key=f"burst-{idx}",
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
            expected_net_rr=Decimal("1.75"),
            evaluated_at_utc=now,
        )
        decision, token = engine.evaluate(
            proposal=prop,
            evaluation=ev,
            instrument=_inst(),
            tick=tick,
            portfolio=pm.snapshot(now_utc=now),
            now_utc=now,
        )
        assert decision.verdict == "REJECTED"
        assert "KILL_SWITCH_ACTIVE" in decision.rejection_codes
        assert token is None
