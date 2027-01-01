"""Unit test verifying Risk Gate 5 auto-trips KillSwitch to HALT_NEW_ENTRIES on weekly DD."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import TickEvent
from app.domain.portfolio import PortfolioSnapshotDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.market_data.store import MarketDataStore
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


@pytest.mark.unit
def test_risk_gate5_weekly_dd_breach_halts_new_entries(tmp_path: Path) -> None:
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    re = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08510"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    pf = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("9550"),
        equity=Decimal("9550"),
        margin_used=Decimal("0"),
        free_margin=Decimal("9550"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("9600"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=Decimal("0.5"),
        weekly_dd_pct=Decimal("4.5"),
        max_dd_pct=Decimal("4.5"),
        open_positions_count=0,
        captured_at_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="w-dd",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.8"),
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
    dec, _ = re.evaluate(
        proposal=prop, evaluation=ev, instrument=inst, tick=tick, portfolio=pf, now_utc=now
    )
    assert "WEEKLY_DD_BREACHED" in dec.rejection_codes
    assert ks.effective_state == KillSwitchState.HALT_NEW_ENTRIES
