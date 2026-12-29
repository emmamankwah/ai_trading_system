"""Unit and security tests for DeterministicRiskEngine, exact sizing, and Ed25519 tokens."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.portfolio import PortfolioSnapshotDTO
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy
from app.risk.sizing import compute_pip_value_per_std_lot, compute_position_size_lots


def _eurusd() -> InstrumentDTO:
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


def _portfolio(dd_pct: Decimal = Decimal("0")) -> PortfolioSnapshotDTO:
    return PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10000"),
        equity=Decimal("10000"),
        margin_used=Decimal("0"),
        free_margin=Decimal("10000"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("10000"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=dd_pct,
        weekly_dd_pct=dd_pct,
        max_dd_pct=dd_pct,
        open_positions_count=0,
    )


def _setup_engine(tmp_path: Path, armed: bool = True) -> DeterministicRiskEngine:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(sentinel_path=tmp_path / "LOCK", audit_log=audit)
    if armed:
        ks.rearm(
            actor_id="op",
            note="Verified clean test startup for risk engine.",
            phrase=REQUIRED_REARM_PHRASE,
        )
    return DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)


@pytest.mark.unit
def test_sizing_enforces_decimal_and_round_floor() -> None:
    pip_val = compute_pip_value_per_std_lot(
        symbol="EURUSD",
        pip_size=Decimal("0.0001"),
        contract_size=Decimal("100000"),
        entry_price=Decimal("1.1000"),
    )
    assert pip_val == Decimal("10.0000")

    with pytest.raises(TypeError):
        compute_position_size_lots(
            equity=10000.0,  # type: ignore[arg-type]
            risk_pct=Decimal("0.5"),
            sl_pips=Decimal("20"),
            pip_value_per_std_lot=pip_val,
            lot_step=Decimal("0.01"),
            min_lot=Decimal("0.01"),
            max_lot=Decimal("10"),
        )

    lots = compute_position_size_lots(
        equity=Decimal("10000"),
        risk_pct=Decimal("0.5"),
        sl_pips=Decimal("20"),
        pip_value_per_std_lot=pip_val,
        lot_step=Decimal("0.01"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10"),
    )
    assert lots == Decimal("0.23")


@pytest.mark.security
def test_risk_engine_blocks_when_kill_switch_locked_or_self_approved(tmp_path: Path) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    inst = _eurusd()
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="p-1",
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

    # Locked out kill switch blocks trade
    eng_locked = _setup_engine(tmp_path / "locked", armed=False)
    ev_pass = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_b",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    dec, tok = eng_locked.evaluate(
        proposal=prop,
        evaluation=ev_pass,
        instrument=inst,
        tick=tick,
        portfolio=_portfolio(),
        now_utc=now,
    )
    assert dec.verdict == "REJECTED"
    assert tok is None
    assert "KILL_SWITCH_ACTIVE" in dec.rejection_codes

    # Self-approval blocked even when ARMED
    eng_armed = _setup_engine(tmp_path / "armed", armed=True)
    ev_self = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="strat_a",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    dec2, tok2 = eng_armed.evaluate(
        proposal=prop,
        evaluation=ev_self,
        instrument=inst,
        tick=tick,
        portfolio=_portfolio(),
        now_utc=now,
    )
    assert dec2.verdict == "REJECTED"
    assert tok2 is None
    assert "SELF_APPROVAL_BLOCKED" in dec2.rejection_codes


@pytest.mark.security
def test_risk_engine_approves_valid_proposal_and_daily_dd_trips_kill_switch(tmp_path: Path) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    eng = _setup_engine(tmp_path, armed=True)
    inst = _eurusd()
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="p-valid",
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
        portfolio=_portfolio(),
        now_utc=now,
    )
    assert dec.verdict == "APPROVED"
    assert tok is not None
    assert tok.symbol == "EURUSD"

    # Duplicate proposal rejected
    dec_dup, tok_dup = eng.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=_portfolio(),
        now_utc=now,
    )
    assert dec_dup.verdict == "REJECTED"
    assert tok_dup is None
    assert "DUPLICATE_PROPOSAL" in dec_dup.rejection_codes

    # Daily DD breach trips kill switch
    prop2 = prop.model_copy(update={"idempotency_key": "p-dd"})
    dec_dd, tok_dd = eng.evaluate(
        proposal=prop2,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=_portfolio(dd_pct=Decimal("2.5")),
        now_utc=now,
    )
    assert dec_dd.verdict == "REJECTED"
    assert tok_dd is None
    assert "DAILY_DD_BREACHED" in dec_dd.rejection_codes
    assert eng._ks.effective_state == KillSwitchState.HALT_NEW_ENTRIES
