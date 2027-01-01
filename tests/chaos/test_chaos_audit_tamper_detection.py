"""Chaos test: tampering with hash or actor fields breaks audit chain verification."""

from __future__ import annotations

from app.db.audit import InMemoryAuditLog


def test_tampered_middle_record_hash_pinpoints_exact_sequence_id() -> None:
    log = InMemoryAuditLog()
    for i in range(6):
        log.append(
            actor_zone="ZONE_2_RISK",
            actor_id="risk_engine",
            event_type="risk.decision",
            entity_type="decision",
            entity_id=f"d-{i}",
            payload={"verdict": "APPROVED", "idx": i},
        )
    assert log.verify_chain() == (True, 6)
    original = log._entries[2]
    log._entries[2] = original.model_copy(update={"actor_id": "forged_actor"})
    assert log.verify_chain() == (False, 3)
