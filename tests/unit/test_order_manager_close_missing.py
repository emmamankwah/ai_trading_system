"""Unit tests verifying OrderManager raises KeyError when closing unknown position ID."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.portfolio.manager import PortfolioManager
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_order_manager_close_missing_position_raises_key_error(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    om = OrderManager(
        adapter=PaperSimulatorAdapter(public_key=pub, kill_switch=ks),
        portfolio_manager=PortfolioManager(),
    )
    with pytest.raises(KeyError):
        om.close_position_by_id(
            position_id=uuid4(),
            exit_price=Decimal("1.08500"),
            contract_size=Decimal("100000"),
            reason="manual",
        )
