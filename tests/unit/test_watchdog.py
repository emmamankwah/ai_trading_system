"""Unit tests for HealthAndReconciliationWatchdog stale feed and mismatch trips."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.alerts import AlertManager
from app.monitoring.watchdog import HealthAndReconciliationWatchdog
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_watchdog_trips_halt_on_stale_feed_and_lockout_on_mismatch(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    alerts = AlertManager()
    wd = HealthAndReconciliationWatchdog(kill_switch=ks, alerts=alerts, max_stale_seconds=15.0)
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)

    healthy = wd.evaluate_once(
        host_utc=now,
        reference_utc=now,
        latest_tick_age_seconds=2.0,
        broker_tickets={"1"},
        local_tickets={"1"},
    )
    assert healthy.healthy is True
    assert alerts.unacked_count == 0

    stale = wd.evaluate_once(
        host_utc=now,
        reference_utc=now + timedelta(seconds=3),
        latest_tick_age_seconds=25.0,
        broker_tickets={"1"},
        local_tickets={"1"},
    )
    assert stale.healthy is False
    assert ks.effective_state == KillSwitchState.HALT_NEW_ENTRIES
    assert alerts.unacked_count >= 2

    mismatch = wd.evaluate_once(
        host_utc=now,
        reference_utc=now,
        latest_tick_age_seconds=1.0,
        broker_tickets={"1", "2"},
        local_tickets={"1"},
    )
    assert mismatch.reconciliation_ok is False
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
