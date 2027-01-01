"""SystemControlRepository tracking authoritative kill-switch state transitions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.domain.enums import KillSwitchState


@dataclass(frozen=True)
class KillSwitchTransitionRecord:
    previous_state: KillSwitchState
    new_state: KillSwitchState
    trigger_source: str
    trigger_reason: str
    actor_id: str
    occurred_at_utc: datetime


class SystemControlRepository:
    """Tracks current kill-switch state and immutable transition history."""

    def __init__(self, initial_state: KillSwitchState = KillSwitchState.LOCKED_OUT) -> None:
        self._state = initial_state
        self._history: list[KillSwitchTransitionRecord] = []

    @property
    def current_state(self) -> KillSwitchState:
        return self._state

    def record_transition(
        self,
        *,
        new_state: KillSwitchState,
        trigger_source: str,
        trigger_reason: str,
        actor_id: str,
        occurred_at_utc: datetime | None = None,
    ) -> KillSwitchTransitionRecord:
        rec = KillSwitchTransitionRecord(
            previous_state=self._state,
            new_state=new_state,
            trigger_source=trigger_source,
            trigger_reason=trigger_reason,
            actor_id=actor_id,
            occurred_at_utc=(occurred_at_utc or datetime.now(UTC)).astimezone(UTC),
        )
        self._state = new_state
        self._history.append(rec)
        return rec

    def list_history(self) -> list[KillSwitchTransitionRecord]:
        return list(self._history)
