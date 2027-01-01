"""Unit test verifying OrderStatus enum completeness and KillSwitchController legal edges."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState, OrderStatus
from app.domain.events import InvalidTransitionError
from app.risk.kill_switch import KillSwitchController


def test_order_status_enum_contains_core_lifecycle_states() -> None:
    vals = {s.value for s in OrderStatus}
    assert {
        "RISK_APPROVED",
        "SUBMITTING",
        "FILLED",
        "GATEWAY_REJECTED",
        "CANCELLED",
        "UNKNOWN_RECONCILING",
    }.issubset(vals)
    assert len(vals) == 10


def test_kill_switch_rejects_illegal_locked_out_to_flatten_edge(tmp_path: Path) -> None:
    ks = KillSwitchController(
        sentinel_path=tmp_path / "STOP",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.LOCKED_OUT,
    )
    with pytest.raises(InvalidTransitionError):
        ks.trip(
            target_state=KillSwitchState.EMERGENCY_FLATTEN,
            actor_id="test",
            trigger_source="test",
            reason="invalid edge",
        )
