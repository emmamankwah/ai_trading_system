"""Unit tests for ReconciliationService matched vs unmapped LOCKED_OUT."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.reconciliation import ReconciliationService
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_reconciliation_service_trips_locked_out_on_mismatch(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    rec = ReconciliationService()
    ok = rec.reconcile(broker_tickets={"1001"}, local_tickets={"1001"}, kill_switch=ks)
    assert ok.matched is True
    assert ks.effective_state == KillSwitchState.ARMED

    bad = rec.reconcile(broker_tickets={"1001", "9999"}, local_tickets={"1001"}, kill_switch=ks)
    assert bad.matched is False
    assert bad.unmapped_broker_tickets == ("9999",)
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
