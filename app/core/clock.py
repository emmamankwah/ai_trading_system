"""UTC clock abstraction for deterministic testing."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Clock protocol returning timezone-aware UTC datetimes."""

    def now_utc(self) -> datetime: ...


class SystemClock:
    """Production system clock returning UTC `datetime`."""

    def now_utc(self) -> datetime:
        return datetime.now(UTC)


class FixedClock:
    """Deterministic test clock pinned to a fixed UTC timestamp."""

    def __init__(self, fixed_time: datetime) -> None:
        if fixed_time.tzinfo is None:
            raise ValueError("FixedClock requires a timezone-aware UTC datetime")
        self._time = fixed_time.astimezone(UTC)

    def now_utc(self) -> datetime:
        return self._time

    def advance(self, delta_seconds: float) -> None:
        from datetime import timedelta

        self._time = self._time + timedelta(seconds=delta_seconds)
