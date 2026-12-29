"""Unit and security tests for hash-chained audit log and 4-state Kill Switch."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.db.audit import InMemoryAuditLog
from app.domain.enums import KillSwitchState
from app.domain.events import InvalidTransitionError, SafetyInvariantError
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.risk.kill_switch import KillSwitchController


@pytest.mark.security
def test_audit_log_hash_chain_detects_tampering() -> None:
    log = InMemoryAuditLog()
    log.append(
        actor_zone="ZONE_3_RISK",
        actor_id="risk_engine",
        event_type="risk.verdict.issued",
        entity_type="risk_decision",
        entity_id="d1",
        payload={"verdict": "REJECTED"},
    )
    log.append(
        actor_zone="ZONE_3_RISK",
        actor_id="risk_engine",
        event_type="risk.verdict.issued",
        entity_type="risk_decision",
        entity_id="d2",
        payload={"verdict": "APPROVED"},
    )
    assert log.verify_chain() == (True, 2)

    # Tamper with first entry's payload
    log._entries[0].payload["verdict"] = "APPROVED"
    ok, broken_seq = log.verify_chain()
    assert ok is False
    assert broken_seq == 1


@pytest.mark.security
def test_kill_switch_defaults_locked_out_and_enforces_rearm_gates(tmp_path: Path) -> None:
    sentinel = tmp_path / "KILL_SWITCH.LOCK"
    audit = InMemoryAuditLog()
    ks = KillSwitchController(sentinel_path=sentinel, audit_log=audit)

    assert ks.effective_state == KillSwitchState.LOCKED_OUT

    # Cannot trip to ARMED
    with pytest.raises(SafetyInvariantError):
        ks.trip(
            target_state=KillSwitchState.ARMED,
            actor_id="rogue",
            trigger_source="test",
            reason="bypass attempt",
        )

    # Sentinel blocks re-arm even with valid phrase & note
    sentinel.write_text("LOCKED\n", encoding="utf-8")
    with pytest.raises(SafetyInvariantError, match="OS_SENTINEL_CLEARED"):
        ks.rearm(
            actor_id="operator",
            note="All checks investigated and confirmed safe.",
            phrase=REQUIRED_REARM_PHRASE,
        )

    # Remove sentinel -> bad phrase still blocked
    sentinel.unlink()
    with pytest.raises(SafetyInvariantError, match="phrase"):
        ks.rearm(
            actor_id="operator",
            note="All checks investigated and confirmed safe.",
            phrase="re-arm demo trading",
        )

    # Valid Gate 1 + Gate 2 re-arm succeeds
    res = ks.rearm(
        actor_id="operator",
        note="Root cause resolved and verified on demo environment.",
        phrase=REQUIRED_REARM_PHRASE,
        idempotency_key="rearm-1",
    )
    assert res.state == KillSwitchState.ARMED

    # Trip with idempotency key
    t1 = ks.trip(
        target_state=KillSwitchState.HALT_NEW_ENTRIES,
        actor_id="operator",
        trigger_source="manual",
        reason="Operator manual halt",
        idempotency_key="trip-1",
    )
    t2 = ks.trip(
        target_state=KillSwitchState.HALT_NEW_ENTRIES,
        actor_id="operator",
        trigger_source="manual",
        reason="Operator manual halt",
        idempotency_key="trip-1",
    )
    assert t1.state == KillSwitchState.HALT_NEW_ENTRIES
    assert t1 == t2

    # Escalate to EMERGENCY_FLATTEN -> cannot directly rearm
    ks.trip(
        target_state=KillSwitchState.EMERGENCY_FLATTEN,
        actor_id="operator",
        trigger_source="manual",
        reason="Flatten all demo positions",
    )
    with pytest.raises(InvalidTransitionError):
        ks.rearm(
            actor_id="operator",
            note="Attempting illegal re-arm from flatten state.",
            phrase=REQUIRED_REARM_PHRASE,
        )
