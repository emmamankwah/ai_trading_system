"""Unit test verifying HealthAndReconciliationWatchdog stays silent when all probes pass."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.alerts import AlertManager
from app.monitoring.watchdog import HealthAndReconciliationWatchdog
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_watchdog_all_clear_emits_no_alerts(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    alerts = AlertManager()
    wd = HealthAndReconciliationWatchdog(kill_switch=ks, alerts=alerts)
    now = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
    report = wd.evaluate_once(
        host_utc=now,
        reference_utc=now,
        latest_tick_age_seconds=None,
        broker_tickets=set(),
        local_tickets=set(),
    )
    assert report.healthy is True
    assert alerts.list_alerts() == []
    assert ks.effective_state == KillSwitchState.ARMED
