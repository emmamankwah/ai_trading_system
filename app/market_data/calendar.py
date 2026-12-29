"""Anti-look-ahead economic calendar guard with tiered news blackouts (Harmonized C3)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol

from app.domain.market import EconomicEventDTO

# (minutes_before, minutes_after)
_TIERED_BLACKOUT_WINDOWS: dict[str, tuple[int, int]] = {
    "CENTRAL_BANK": (30, 60),
    "MACRO_T1": (20, 30),
    "MACRO_T2": (10, 10),
}


class CalendarProvider(Protocol):
    """Protocol for pluggable economic calendar providers."""

    def list_events(self, *, as_of_utc: datetime) -> list[EconomicEventDTO]: ...


def compute_blackout_window(event: EconomicEventDTO) -> tuple[datetime, datetime]:
    """Return `(start_utc, end_utc)` blackout interval for an economic event."""
    before_min, after_min = _TIERED_BLACKOUT_WINDOWS.get(event.category, (10, 10))
    sched = event.scheduled_time_utc.astimezone(UTC)
    return (
        sched - timedelta(minutes=before_min),
        sched + timedelta(minutes=after_min),
    )


class EconomicCalendarGuard:
    """Filters events strictly without look-ahead and evaluates active news blackouts."""

    def __init__(self, events: list[EconomicEventDTO] | None = None) -> None:
        self._events: list[EconomicEventDTO] = list(events) if events else []

    def add_event(self, event: EconomicEventDTO) -> None:
        start, end = compute_blackout_window(event)
        enriched = event.model_copy(
            update={"blackout_start_utc": start, "blackout_end_utc": end}
        )
        self._events.append(enriched)

    def list_events(
        self, *, as_of_utc: datetime, enforce_point_in_time: bool = True
    ) -> list[EconomicEventDTO]:
        """Return events visible as of `as_of_utc`.

        When `enforce_point_in_time=True`, events whose `actual` is only visible after
        `max(released_time_utc, ingested_at_utc)` are redacted if not yet available.
        """
        as_of = as_of_utc.astimezone(UTC)
        out: list[EconomicEventDTO] = []
        for ev in self._events:
            if enforce_point_in_time:
                avail = ev.ingested_at_utc.astimezone(UTC)
                if ev.released_time_utc is not None:
                    avail = max(avail, ev.released_time_utc.astimezone(UTC))
                if avail > as_of:
                    ev = ev.model_copy(update={"actual": None})
            out.append(ev)
        return out

    def is_blackout_active(self, currency: str, now_utc: datetime) -> EconomicEventDTO | None:
        """Return the blocking event if `now_utc` falls inside a blackout for `currency`."""
        now = now_utc.astimezone(UTC)
        for ev in self._events:
            if ev.currency != currency:
                continue
            start = ev.blackout_start_utc
            end = ev.blackout_end_utc
            if start is None or end is None:
                start, end = compute_blackout_window(ev)
            if start <= now <= end:
                return ev
        return None
