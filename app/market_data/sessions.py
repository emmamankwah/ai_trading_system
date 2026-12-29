"""DST-safe IANA Forex session and rollover guard (Harmonized C3).

Uses `zoneinfo.ZoneInfo` exclusively — zero hardcoded UTC rollover offsets.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from app.domain.market import ActiveBlackoutDTO, SessionStateDTO

NY_TZ = ZoneInfo("America/New_York")
LONDON_TZ = ZoneInfo("Europe/London")
TOKYO_TZ = ZoneInfo("Asia/Tokyo")
SYDNEY_TZ = ZoneInfo("Australia/Sydney")

SessionName = Literal["SYDNEY", "TOKYO", "LONDON", "NEW_YORK"]


def _is_between(t: time, start: time, end: time) -> bool:
    if start <= end:
        return start <= t < end
    return t >= start or t < end


class SessionCalendar:
    """Computes active Forex sessions, stale thresholds, and rollover/weekend blackouts."""

    def evaluate(self, now_utc: datetime) -> SessionStateDTO:
        ts = now_utc.astimezone(UTC)
        ny = ts.astimezone(NY_TZ)
        ldn = ts.astimezone(LONDON_TZ)
        tky = ts.astimezone(TOKYO_TZ)
        syd = ts.astimezone(SYDNEY_TZ)

        active: list[SessionName] = []
        if _is_between(syd.time(), time(8, 0), time(17, 0)):
            active.append("SYDNEY")
        if _is_between(tky.time(), time(9, 0), time(18, 0)):
            active.append("TOKYO")
        if _is_between(ldn.time(), time(8, 0), time(17, 0)):
            active.append("LONDON")
        if _is_between(ny.time(), time(8, 0), time(17, 0)):
            active.append("NEW_YORK")

        stale_regime: Literal["ACTIVE_5S", "OFFPEAK_15S"] = (
            "ACTIVE_5S" if ("LONDON" in active or "NEW_YORK" in active) else "OFFPEAK_15S"
        )

        blackout = self._compute_blackout(ny)
        return SessionStateDTO(
            as_of_utc=ts,
            active_sessions=active,
            stale_regime=stale_regime,
            active_blackout=blackout,
        )

    def stale_threshold_seconds(self, now_utc: datetime) -> int:
        state = self.evaluate(now_utc)
        return 5 if state.stale_regime == "ACTIVE_5S" else 15

    def _compute_blackout(self, ny: datetime) -> ActiveBlackoutDTO | None:
        wd = ny.weekday()  # Mon=0 .. Fri=4, Sat=5, Sun=6
        t = ny.time()

        # Weekend closure: Friday >= 15:00 NY through Sunday < 17:00 NY
        if wd == 4 and t >= time(15, 0):
            sunday_end = (ny + timedelta(days=2)).replace(
                hour=18, minute=0, second=0, microsecond=0
            )
            return ActiveBlackoutDTO(
                kind="FRIDAY_CUTOFF",
                label="Friday cutoff (15:00 NY)",
                ends_at_utc=sunday_end.astimezone(UTC),
            )
        if wd == 5:
            sunday_end = (ny + timedelta(days=1)).replace(
                hour=18, minute=0, second=0, microsecond=0
            )
            return ActiveBlackoutDTO(
                kind="SESSION",
                label="Weekend market closed",
                ends_at_utc=sunday_end.astimezone(UTC),
            )
        if wd == 6 and t < time(17, 0):
            sunday_end = ny.replace(hour=18, minute=0, second=0, microsecond=0)
            return ActiveBlackoutDTO(
                kind="SESSION",
                label="Weekend market closed",
                ends_at_utc=sunday_end.astimezone(UTC),
            )

        # Sunday open blackout: 17:00-18:00 NY
        if wd == 6 and time(17, 0) <= t < time(18, 0):
            ends = ny.replace(hour=18, minute=0, second=0, microsecond=0)
            return ActiveBlackoutDTO(
                kind="SESSION",
                label="Sunday open blackout (17:00-18:00 NY)",
                ends_at_utc=ends.astimezone(UTC),
            )

        # Daily rollover blackout: 16:50-17:30 NY (Mon-Thu)
        if wd in {0, 1, 2, 3} and time(16, 50) <= t < time(17, 30):
            ends = ny.replace(hour=17, minute=30, second=0, microsecond=0)
            return ActiveBlackoutDTO(
                kind="ROLLOVER",
                label="Daily rollover blackout (16:50-17:30 NY)",
                ends_at_utc=ends.astimezone(UTC),
            )

        return None
