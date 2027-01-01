"""Unit tests for Gate 3 median spread spike, session guard, and Gate 6 dollar risk math."""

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
def test_gate3_median_spread_spike_and_session_guard_and_gate6_math(tmp_path: Path) -> None:
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    re = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    pf = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10000"),
        equity=Decimal("10000"),
        margin_used=Decimal("0"),
        free_margin=Decimal("10000"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("10000"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=0,
        captured_at_utc=now,
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08518"),
        spread_pips=Decimal("1.8"),
        ts_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="g3-spike",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08518"),
        proposed_sl=Decimal("1.08318"),
        proposed_tp=Decimal("1.08918"),
        confidence=Decimal("0.8"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("1.9"),
    )

    # 1.8p > 2.5 * 0.5p (1.25p) rolling median -> rejected
    dec_spike, _ = re.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pf,
        now_utc=now,
        rolling_median_spread_pips=Decimal("0.5"),
    )
    assert "SPREAD_TOO_WIDE" in dec_spike.rejection_codes

    # Session blocked -> rejected
    dec_sess, _ = re.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pf,
        now_utc=now,
        session_blocked=True,
    )
    assert "SESSION_BLOCKED" in dec_sess.rejection_codes

    # Valid run emits exact $50.00 math string on Gate 6
    dec_ok, _ = re.evaluate(
        proposal=prop, evaluation=ev, instrument=inst, tick=tick, portfolio=pf, now_utc=now
    )
    assert dec_ok.verdict == "APPROVED"
    g6 = [c for c in dec_ok.rule_checks if c.gate == 6]
    assert g6 and g6[0].math is not None and "budget=$50.00" in g6[0].math
