"""HealthAndReconciliationWatchdog coordinating feed freshness, NTP, and reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import KillSwitchState
from app.monitoring.alerts import AlertManager
from app.monitoring.clock_watchdog import ClockSkewWatchdog
from app.monitoring.reconciliation import ReconciliationService
from app.risk.kill_switch import KillSwitchController


@dataclass(frozen=True)
class WatchdogReport:
    healthy: bool
    feed_ok: bool
    clock_ok: bool
    reconciliation_ok: bool


class HealthAndReconciliationWatchdog:
    """Evaluates runtime safety probes and auto-trips protective kill-switch states."""

    def __init__(
        self,
        *,
        kill_switch: KillSwitchController,
        alerts: AlertManager | None = None,
        clock_watchdog: ClockSkewWatchdog | None = None,
        reconciler: ReconciliationService | None = None,
        max_stale_seconds: float = 15.0,
    ) -> None:
        self._ks = kill_switch
        self._alerts = alerts
        self._clock = clock_watchdog or ClockSkewWatchdog()
        self._reconciler = reconciler or ReconciliationService()
        self._max_stale = max_stale_seconds

    def evaluate_once(
        self,
        *,
        host_utc: datetime,
        reference_utc: datetime,
        latest_tick_age_seconds: float | None,
        broker_tickets: set[str],
        local_tickets: set[str],
    ) -> WatchdogReport:
        feed_ok = (
            latest_tick_age_seconds is None or latest_tick_age_seconds <= self._max_stale
        )
        if not feed_ok and latest_tick_age_seconds is not None:
            self._ks.trip(
                target_state=KillSwitchState.HALT_NEW_ENTRIES,
                actor_id="health_watchdog",
                trigger_source="stale_feed_breaker",
                reason=f"Feed stale ({latest_tick_age_seconds:.1f}s > {self._max_stale:.1f}s)",
            )
            if self._alerts is not None:
                self._alerts.emit(
                    severity="WARNING",
                    code="STALE_FEED_HALT",
                    message=f"Feed stale ({latest_tick_age_seconds:.1f}s); halted new entries.",
                    now_utc=host_utc,
                )

        clock_res = self._clock.check(
            host_utc=host_utc, reference_utc=reference_utc, kill_switch=self._ks
        )
        if not clock_res.ok and self._alerts is not None:
            self._alerts.emit(
                severity="WARNING",
                code="NTP_SKEW_EXCEEDED",
                message=f"Clock skew {clock_res.skew_ms}ms exceeded 2000ms limit.",
                now_utc=host_utc,
            )

        rec_res = self._reconciler.reconcile(
            broker_tickets=broker_tickets,
            local_tickets=local_tickets,
            kill_switch=self._ks,
            now_utc=host_utc,
        )
        if not rec_res.matched and self._alerts is not None:
            self._alerts.emit(
                severity="CRITICAL",
                code="RECONCILIATION_MISMATCH",
                message=(
                    f"Mismatch unmapped={rec_res.unmapped_broker_tickets} "
                    f"missing={rec_res.missing_broker_tickets}"
                ),
                now_utc=host_utc,
            )

        return WatchdogReport(
            healthy=feed_ok and clock_res.ok and rec_res.matched,
            feed_ok=feed_ok,
            clock_ok=clock_res.ok,
            reconciliation_ok=rec_res.matched,
        )
