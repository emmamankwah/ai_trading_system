"""Unit test verifying Risk Gate 7 enforces max effective leverage cap <= 5.0x."""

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


@pytest.mark.unit
def test_risk_gate7_blocks_leverage_above_5x(tmp_path: Path) -> None:
    now = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    re = DeterministicRiskEngine(
        policy=RiskPolicy(max_currency_exposure_pct=Decimal("5.0")), kill_switch=ks
    )
    inst = MarketDataStore().get_instrument("GBPUSD")
    assert inst is not None
    open_pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.50"),
        remaining_lot=Decimal("0.50"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08400"),
        current_tp=Decimal("1.08900"),
    )  # 50k notional on 10k equity = 5.0x already
    pf = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10000"),
        equity=Decimal("10000"),
        margin_used=Decimal("500"),
        free_margin=Decimal("9500"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("10000"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=1,
        captured_at_utc=now,
    )
    tick = TickEvent(
        symbol="GBPUSD",
        bid=Decimal("1.26500"),
        ask=Decimal("1.26512"),
        spread_pips=Decimal("1.2"),
        ts_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="lev-cap",
        strategy_id="strat_hybrid_v1",
        symbol="GBPUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.26512"),
        proposed_sl=Decimal("1.26312"),
        proposed_tp=Decimal("1.26912"),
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
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pf,
        now_utc=now,
        open_positions=[open_pos],
    )
    assert "LEVERAGE_CAP_EXCEEDED" in dec.rejection_codes
