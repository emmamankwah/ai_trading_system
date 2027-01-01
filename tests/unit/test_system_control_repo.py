"""Unit tests for SystemControlRepository state transition history."""

from __future__ import annotations

import pytest

from app.db.system_control_repo import SystemControlRepository
from app.domain.enums import KillSwitchState


@pytest.mark.unit
def test_system_control_repo_tracks_transitions() -> None:
    repo = SystemControlRepository()
    assert repo.current_state == KillSwitchState.LOCKED_OUT
    r1 = repo.record_transition(
        new_state=KillSwitchState.ARMED,
        trigger_source="operator_rearm",
        trigger_reason="Preflight passed",
        actor_id="operator",
    )
    assert r1.previous_state == KillSwitchState.LOCKED_OUT
    assert repo.current_state == KillSwitchState.ARMED
    repo.record_transition(
        new_state=KillSwitchState.HALT_NEW_ENTRIES,
        trigger_source="stale_feed",
        trigger_reason="Feed age 20s",
        actor_id="watchdog",
    )
    assert len(repo.list_history()) == 2
