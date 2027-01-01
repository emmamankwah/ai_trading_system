"""Unit test verifying SystemControlRepository returns immutable copy of transition history."""

from __future__ import annotations

import pytest

from app.db.system_control_repo import SystemControlRepository
from app.domain.enums import KillSwitchState


@pytest.mark.unit
def test_system_control_history_copy_isolation() -> None:
    repo = SystemControlRepository()
    repo.record_transition(
        new_state=KillSwitchState.ARMED,
        trigger_source="operator",
        trigger_reason="ok",
        actor_id="op",
    )
    h = repo.list_history()
    h.clear()
    assert len(repo.list_history()) == 1
