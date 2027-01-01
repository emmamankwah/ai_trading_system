"""ReconciliationService comparing broker tickets against PortfolioManager open positions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.domain.enums import KillSwitchState
from app.risk.kill_switch import KillSwitchController


@dataclass(frozen=True)
class ReconciliationOutcome:
    matched: bool
    unmapped_broker_tickets: tuple[str, ...]
    missing_broker_tickets: tuple[str, ...]
    checked_at_utc: datetime


class ReconciliationService:
    """Detects broker-vs-local position drift and trips LOCKED_OUT on mismatch."""

    def __init__(self) -> None:
        self._last_outcome: ReconciliationOutcome | None = None

    @property
    def last_outcome(self) -> ReconciliationOutcome | None:
        return self._last_outcome

    def reconcile(
        self,
        *,
        broker_tickets: set[str],
        local_tickets: set[str],
        kill_switch: KillSwitchController | None = None,
        now_utc: datetime | None = None,
    ) -> ReconciliationOutcome:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        unmapped = tuple(sorted(broker_tickets - local_tickets))
        missing = tuple(sorted(local_tickets - broker_tickets))
        matched = len(unmapped) == 0 and len(missing) == 0
        outcome = ReconciliationOutcome(
            matched=matched,
            unmapped_broker_tickets=unmapped,
            missing_broker_tickets=missing,
            checked_at_utc=now,
        )
        self._last_outcome = outcome
        if not matched and kill_switch is not None:
            kill_switch.trip(
                target_state=KillSwitchState.LOCKED_OUT,
                actor_id="reconciliation_service",
                trigger_source="reconciliation_mismatch",
                reason=f"Position mismatch unmapped={unmapped} missing={missing}",
            )
        return outcome
