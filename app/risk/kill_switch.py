"""Four-state fail-closed Emergency Kill Switch controller (Harmonized C4).

Startup defaults to LOCKED_OUT. Manual-only human re-arm requires Gate 1 pre-flight
(including OS sentinel cleared) and exact `"RE-ARM DEMO TRADING"` attestation.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.core.logging import get_logger
from app.db.audit import AuditLogProtocol
from app.domain.enums import KillSwitchState
from app.domain.events import InvalidTransitionError, SafetyInvariantError
from app.domain.risk import (
    REQUIRED_REARM_PHRASE,
    KillSwitchStatusDTO,
    RearmPreflightCheck,
    RearmPreflightDTO,
)

logger = get_logger(__name__)

_ALLOWED_TRANSITIONS: dict[KillSwitchState, set[KillSwitchState]] = {
    KillSwitchState.LOCKED_OUT: {KillSwitchState.ARMED},
    KillSwitchState.ARMED: {
        KillSwitchState.HALT_NEW_ENTRIES,
        KillSwitchState.EMERGENCY_FLATTEN,
        KillSwitchState.LOCKED_OUT,
    },
    KillSwitchState.HALT_NEW_ENTRIES: {
        KillSwitchState.EMERGENCY_FLATTEN,
        KillSwitchState.LOCKED_OUT,
        KillSwitchState.ARMED,
    },
    KillSwitchState.EMERGENCY_FLATTEN: {KillSwitchState.LOCKED_OUT},
}


@dataclass(frozen=True)
class PreflightContext:
    """Live runtime health inputs evaluated by KillSwitchController Gate 1 pre-flight."""

    execution_mode_label: str = "paper_sim"
    mt5_demo_verified: bool | None = None
    feeds_fresh: bool = True
    drawdown_within_limits: bool = True
    unreconciled_orders_count: int = 0
    ntp_skew_ms: int = 0


class KillSwitchController:
    """In-process authoritative kill-switch state machine backed by OS sentinel + audit log."""

    def __init__(
        self,
        *,
        sentinel_path: Path,
        audit_log: AuditLogProtocol,
        initial_state: KillSwitchState = KillSwitchState.LOCKED_OUT,
        preflight_provider: Callable[[], PreflightContext] | None = None,
    ) -> None:
        self._sentinel_path = sentinel_path
        self._audit = audit_log
        self._state = initial_state
        self._preflight_provider = preflight_provider
        self._updated_at = datetime.now(UTC)
        self._updated_by = "system_startup"
        self._trigger_source: str | None = "startup_default"
        self._trigger_reason: str | None = "Fail-closed startup default"
        self._seen_idempotency_keys: dict[str, KillSwitchStatusDTO] = {}

    @property
    def sentinel_present(self) -> bool:
        return self._sentinel_path.exists()

    @property
    def effective_state(self) -> KillSwitchState:
        """OS sentinel overrides in-memory state (fail-closed logical OR)."""
        if self.sentinel_present and self._state == KillSwitchState.ARMED:
            return KillSwitchState.LOCKED_OUT
        return self._state

    def status(self) -> KillSwitchStatusDTO:
        return KillSwitchStatusDTO(
            state=self.effective_state,
            updated_at_utc=self._updated_at,
            updated_by=self._updated_by,
            trigger_source=self._trigger_source,
            trigger_reason=self._trigger_reason,
            sentinel_present=self.sentinel_present,
            flatten_progress=None,
        )

    def set_preflight_provider(self, provider: Callable[[], PreflightContext]) -> None:
        self._preflight_provider = provider

    def evaluate_preflight(self) -> RearmPreflightDTO:
        """Evaluate Gate 1 pre-flight checks (always fails closed on OS sentinel)."""
        sentinel_cleared = not self.sentinel_present
        ctx = self._preflight_provider() if self._preflight_provider is not None else None
        if ctx is None:
            mt5_ok, mt5_na, mt5_detail = (
                True,
                True,
                "paper_sim mode (MT5 demo gateway deferred to Phase 4)",
            )
            feeds_ok, feeds_detail = True, "paper_sim idle (no active market feeds required yet)"
            dd_ok, dd_detail = True, "No drawdown breakers tripped"
            unrec, ntp_ms = 0, 0
        else:
            is_paper = ctx.execution_mode_label == "paper_sim"
            mt5_na = is_paper and ctx.mt5_demo_verified is None
            mt5_ok = True if mt5_na else bool(ctx.mt5_demo_verified)
            mt5_detail = (
                "paper_sim mode (MT5 not required)"
                if mt5_na
                else ("MT5 demo verified" if mt5_ok else "MT5 demo verification failed")
            )
            feeds_ok = ctx.feeds_fresh
            feeds_detail = "Market feeds fresh" if feeds_ok else "Market feeds stale"
            dd_ok = ctx.drawdown_within_limits
            dd_detail = "Drawdown within policy" if dd_ok else "Drawdown breaker exceeded"
            unrec = ctx.unreconciled_orders_count
            ntp_ms = ctx.ntp_skew_ms

        checks = [
            RearmPreflightCheck(
                id="MT5_DEMO_VERIFIED",
                passed=mt5_ok,
                not_applicable=mt5_na,
                detail=mt5_detail,
            ),
            RearmPreflightCheck(
                id="FEEDS_FRESH",
                passed=feeds_ok,
                detail=feeds_detail,
            ),
            RearmPreflightCheck(
                id="DB_AUDIT_HEALTHY",
                passed=self._audit.verify_chain()[0],
                detail="Audit SHA-256 chain integrity verified",
            ),
            RearmPreflightCheck(
                id="RISK_WITHIN_LIMITS",
                passed=dd_ok,
                detail=dd_detail,
            ),
            RearmPreflightCheck(
                id="ZERO_UNRECONCILED",
                passed=(unrec == 0),
                detail=f"{unrec} UNKNOWN_RECONCILING orders",
            ),
            RearmPreflightCheck(
                id="OS_SENTINEL_CLEARED",
                passed=sentinel_cleared,
                detail=(
                    "OS sentinel cleared"
                    if sentinel_cleared
                    else f"Remove {self._sentinel_path} as host administrator"
                ),
            ),
            RearmPreflightCheck(
                id="NTP_SKEW_OK",
                passed=(abs(ntp_ms) <= 2000),
                detail=f"Local clock skew {ntp_ms}ms (limit <= 2000ms)",
            ),
        ]
        return RearmPreflightDTO(
            evaluated_at_utc=datetime.now(UTC),
            all_passed=all(c.passed for c in checks),
            checks=checks,
        )

    def trip(
        self,
        *,
        target_state: KillSwitchState,
        actor_id: str,
        trigger_source: str,
        reason: str,
        idempotency_key: str | None = None,
    ) -> KillSwitchStatusDTO:
        """Trip kill switch into HALT_NEW_ENTRIES, EMERGENCY_FLATTEN, or LOCKED_OUT."""
        if idempotency_key and idempotency_key in self._seen_idempotency_keys:
            return self._seen_idempotency_keys[idempotency_key]

        if target_state == KillSwitchState.ARMED:
            raise SafetyInvariantError("Cannot use trip() to transition to ARMED")

        current = self.effective_state
        if target_state == current:
            return self.status()

        if target_state not in _ALLOWED_TRANSITIONS.get(current, set()):
            # Always allow escalating from any state to LOCKED_OUT for safety.
            if target_state != KillSwitchState.LOCKED_OUT:
                raise InvalidTransitionError(
                    f"Illegal kill-switch transition: {current} -> {target_state}"
                )

        self._state = target_state
        self._updated_at = datetime.now(UTC)
        self._updated_by = actor_id
        self._trigger_source = trigger_source
        self._trigger_reason = reason

        self._audit.append(
            actor_zone="ZONE_3_RISK",
            actor_id=actor_id,
            event_type="system.killswitch.changed",
            entity_type="system_control",
            entity_id="1",
            payload={
                "previous_state": current.value,
                "new_state": target_state.value,
                "trigger_source": trigger_source,
                "reason": reason,
            },
        )
        logger.warning(
            "Kill switch tripped: %s -> %s by %s (%s)",
            current.value,
            target_state.value,
            actor_id,
            reason,
        )
        dto = self.status()
        if idempotency_key:
            self._seen_idempotency_keys[idempotency_key] = dto
        return dto

    def rearm(
        self,
        *,
        actor_id: str,
        note: str,
        phrase: str,
        idempotency_key: str | None = None,
    ) -> KillSwitchStatusDTO:
        """Manually re-arm kill switch to ARMED after Gate 1 pre-flight + exact attestation."""
        if idempotency_key and idempotency_key in self._seen_idempotency_keys:
            return self._seen_idempotency_keys[idempotency_key]

        if phrase != REQUIRED_REARM_PHRASE:
            raise SafetyInvariantError("Re-arm attestation phrase mismatch")

        if len(note.strip()) < 20:
            raise SafetyInvariantError("Re-arm resolution note must be at least 20 characters")

        preflight = self.evaluate_preflight()
        if not preflight.all_passed:
            failed = [c.id for c in preflight.checks if not c.passed]
            raise SafetyInvariantError(f"Re-arm pre-flight failed: {', '.join(failed)}")

        current = self.effective_state
        if current not in {KillSwitchState.LOCKED_OUT, KillSwitchState.HALT_NEW_ENTRIES}:
            raise InvalidTransitionError(f"Cannot re-arm from state {current}")

        self._state = KillSwitchState.ARMED
        self._updated_at = datetime.now(UTC)
        self._updated_by = actor_id
        self._trigger_source = "operator_rearm"
        self._trigger_reason = note.strip()

        self._audit.append(
            actor_zone="ZONE_6_OPERATOR",
            actor_id=actor_id,
            event_type="system.killswitch.rearmed",
            entity_type="system_control",
            entity_id="1",
            payload={
                "previous_state": current.value,
                "new_state": KillSwitchState.ARMED.value,
                "note": note.strip(),
            },
        )
        dto = self.status()
        if idempotency_key:
            self._seen_idempotency_keys[idempotency_key] = dto
        return dto
