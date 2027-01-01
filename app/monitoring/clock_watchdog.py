"""NTP clock-skew watchdog halting new entries when skew > 2000ms (Mission 001 Gap G3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import KillSwitchState
from app.risk.kill_switch import KillSwitchController


@dataclass(frozen=True)
class ClockSkewResult:
    skew_ms: int
    ok: bool


class ClockSkewWatchdog:
    """Monitors host UTC clock against reference broker/DB clock."""

    def __init__(self, *, max_skew_ms: int = 2000) -> None:
        self._max_skew_ms = max_skew_ms

    def check(
        self,
        *,
        host_utc: datetime,
        reference_utc: datetime,
        kill_switch: KillSwitchController | None = None,
    ) -> ClockSkewResult:
        skew_ms = int((host_utc - reference_utc).total_seconds() * 1000.0)
        ok = abs(skew_ms) <= self._max_skew_ms
        if not ok and kill_switch is not None:
            kill_switch.trip(
                target_state=KillSwitchState.HALT_NEW_ENTRIES,
                actor_id="clock_skew_watchdog",
                trigger_source="ntp_skew_exceeded",
                reason=f"Clock skew {skew_ms}ms exceeds limit {self._max_skew_ms}ms",
            )
        return ClockSkewResult(skew_ms=skew_ms, ok=ok)
