"""Chaos test: OS sentinel presence overrides ARMED state and blocks recovery until cleared."""

from __future__ import annotations

from pathlib import Path

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.risk.kill_switch import KillSwitchController


def test_os_sentinel_file_overrides_armed_state_fail_closed(tmp_path: Path) -> None:
    sentinel = tmp_path / "STOP"
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=sentinel,
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    assert ks.effective_state == KillSwitchState.ARMED
    sentinel.write_text("STOP", encoding="utf-8")
    assert ks.sentinel_present is True
    assert ks.effective_state == KillSwitchState.LOCKED_OUT
    sentinel.unlink()
    assert ks.effective_state == KillSwitchState.ARMED
