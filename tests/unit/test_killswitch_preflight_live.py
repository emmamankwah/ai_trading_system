"""Unit tests for KillSwitchController live preflight_provider integration."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.risk.kill_switch import KillSwitchController, PreflightContext


@pytest.mark.unit
def test_kill_switch_preflight_reflects_live_provider(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.LOCKED_OUT,
        preflight_provider=lambda: PreflightContext(
            execution_mode_label="demo_mt5",
            mt5_demo_verified=False,
            feeds_fresh=False,
            drawdown_within_limits=True,
            unreconciled_orders_count=2,
            ntp_skew_ms=3500,
        ),
    )
    pf = ks.evaluate_preflight()
    assert pf.all_passed is False
    failed_ids = {c.id for c in pf.checks if not c.passed}
    assert failed_ids == {"MT5_DEMO_VERIFIED", "FEEDS_FRESH", "ZERO_UNRECONCILED", "NTP_SKEW_OK"}
