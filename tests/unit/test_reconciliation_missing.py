"""Unit tests verifying ReconciliationService handles missing broker tickets safely."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.reconciliation import ReconciliationService
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_reconciliation_detects_missing_local_ticket(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    out = ReconciliationService().reconcile(
        broker_tickets=set(), local_tickets={"777"}, kill_switch=ks
    )
    assert out.matched is False
    assert out.missing_broker_tickets == ("777",)
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
