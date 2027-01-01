"""Unit tests for Risk Engine Gates 5/6/7/8 exposure, margin, rate limits, and cooldown."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import TickEvent
from app.domain.portfolio import PortfolioSnapshotDTO, PositionDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.market_data.store import MarketDataStore
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


def _setup(tmp_path: Path) -> tuple[DeterministicRiskEngine, KillSwitchController, datetime]:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    return DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks), ks, datetime(
        2026, 10, 1, 12, 0, tzinfo=UTC
    )


def _prop_eval(symbol: str, key: str, now: datetime) -> tuple[TradeProposal, StrategyEvaluation]:
    p = TradeProposal(
        idempotency_key=key,
        strategy_id="strat_hybrid_v1",
        symbol=symbol,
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
        proposal_id=p.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    return p, ev


@pytest.mark.unit
def test_risk_gate_6_margin_floor_and_gate_7_pair_exposure(tmp_path: Path) -> None:
    re, _ks, now = _setup(tmp_path)
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08510"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    low_margin = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("1000"),
        equity=Decimal("1000"),
        margin_used=Decimal("190"),
        free_margin=Decimal("810"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("1000"),
        peak_equity=Decimal("1000"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=0,
        captured_at_utc=now,
    )
    p, ev = _prop_eval("EURUSD", "m-floor", now)
    dec, tok = re.evaluate(
        proposal=p, evaluation=ev, instrument=inst, tick=tick, portfolio=low_margin, now_utc=now
    )
    assert dec.verdict == "REJECTED" and tok is None
    assert "INSUFFICIENT_MARGIN" in dec.rejection_codes

    normal_pf = low_margin.model_copy(
        update={
            "balance": Decimal("10000"),
            "equity": Decimal("10000"),
            "margin_used": Decimal("0"),
            "free_margin": Decimal("10000"),
            "daily_start_equity": Decimal("10000"),
            "peak_equity": Decimal("10000"),
            "open_positions_count": 1,
        }
    )
    existing = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.20"),
        remaining_lot=Decimal("0.20"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08300"),
        current_tp=Decimal("1.08900"),
    )
    p2, ev2 = _prop_eval("EURUSD", "pair-dup", now)
    dec2, _ = re.evaluate(
        proposal=p2,
        evaluation=ev2,
        instrument=inst,
        tick=tick,
        portfolio=normal_pf,
        now_utc=now,
        open_positions=[existing],
    )
    assert dec2.verdict == "REJECTED"
    assert "PAIR_EXPOSURE_EXCEEDED" in dec2.rejection_codes


@pytest.mark.unit
def test_risk_gate_8_rate_limit_cooldown_and_gate_5_trips(tmp_path: Path) -> None:
    re, ks, now = _setup(tmp_path)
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
    for idx in range(2):
        p, ev = _prop_eval("EURUSD", f"rl-{idx}", now)
        dec, _ = re.evaluate(
            proposal=p, evaluation=ev, instrument=inst, tick=tick, portfolio=pf, now_utc=now
        )
        assert dec.verdict == "APPROVED"

    p3, ev3 = _prop_eval("EURUSD", "rl-2", now)
    dec3, _ = re.evaluate(
        proposal=p3, evaluation=ev3, instrument=inst, tick=tick, portfolio=pf, now_utc=now
    )
    assert "RATE_LIMIT_EXCEEDED" in dec3.rejection_codes

    re.record_sl_hit("EURUSD", now)
    p4, ev4 = _prop_eval("EURUSD", "cd-1", now + timedelta(minutes=5))
    dec4, _ = re.evaluate(
        proposal=p4,
        evaluation=ev4,
        instrument=inst,
        tick=tick.model_copy(update={"ts_utc": now + timedelta(minutes=5)}),
        portfolio=pf,
        now_utc=now + timedelta(minutes=5),
    )
    assert "SYMBOL_COOLDOWN_ACTIVE" in dec4.rejection_codes

    # Max DD breach auto-trips KillSwitch to LOCKED_OUT
    pf_dd = pf.model_copy(update={"max_dd_pct": Decimal("8.5")})
    p5, ev5 = _prop_eval("EURUSD", "dd-max", now + timedelta(hours=2))
    dec5, _ = re.evaluate(
        proposal=p5,
        evaluation=ev5,
        instrument=inst,
        tick=tick.model_copy(update={"ts_utc": now + timedelta(hours=2)}),
        portfolio=pf_dd,
        now_utc=now + timedelta(hours=2),
    )
    assert "MAX_DD_BREACHED" in dec5.rejection_codes
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
