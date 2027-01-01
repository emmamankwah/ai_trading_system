"""Unit tests for ClockSkewWatchdog threshold and auto-halt trigger."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.monitoring.clock_watchdog import ClockSkewWatchdog
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
def test_clock_skew_watchdog_halts_only_above_limit(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    wd = ClockSkewWatchdog(max_skew_ms=2000)
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)

    ok = wd.check(host_utc=now, reference_utc=now + timedelta(milliseconds=500), kill_switch=ks)
    assert ok.ok is True
    assert ks.effective_state == KillSwitchState.ARMED

    bad = wd.check(host_utc=now, reference_utc=now + timedelta(milliseconds=2500), kill_switch=ks)
    assert bad.ok is False
    assert ks.effective_state == KillSwitchState.HALT_NEW_ENTRIES
