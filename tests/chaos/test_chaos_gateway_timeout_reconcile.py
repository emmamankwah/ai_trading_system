"""Chaos test: broker reconciliation mismatch automatically trips LOCKED_OUT."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.reconciliation import ReconciliationService
from app.risk.kill_switch import KillSwitchController


def test_unmapped_broker_ticket_trips_locked_out(tmp_path: Path) -> None:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "STOP",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    recon = ReconciliationService()
    outcome = recon.reconcile(
        broker_tickets={"T-1", "GHOST-99"},
        local_tickets={"T-1"},
        kill_switch=ks,
        now_utc=datetime(2026, 10, 5, 14, 5, tzinfo=UTC),
    )
    assert outcome.matched is False
    assert outcome.unmapped_broker_tickets == ("GHOST-99",)
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
