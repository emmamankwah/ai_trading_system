"""Unit tests verifying PaperSimulatorAdapter records configured slippage pips on fills."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Side
from app.domain.portfolio import PositionDTO
from app.execution.paper_sim import PaperSimulatorAdapter
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_paper_simulator_close_position_records_slippage_pips(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    sim = PaperSimulatorAdapter(
        public_key=pub, kill_switch=ks, slippage_pips=Decimal("0.3")
    )
    pos = PositionDTO(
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
    order, fill = sim.close_position(
        position=pos, exit_price=Decimal("1.08700"), reason="take_profit", now_utc=datetime.now(UTC)
    )
    assert order.status == OrderStatus.FILLED
    assert fill is not None and fill.slippage_pips == Decimal("0.3")
