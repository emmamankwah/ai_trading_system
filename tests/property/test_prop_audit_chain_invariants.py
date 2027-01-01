"""Property invariants for SHA-256 append-only audit hash chain integrity."""

from __future__ import annotations

import pytest

from app.db.audit import InMemoryAuditLog


@pytest.mark.parametrize("tamper_idx", [0, 2, 4])
def test_any_single_payload_mutation_breaks_chain_at_exact_seq(tamper_idx: int) -> None:
    log = InMemoryAuditLog()
    for i in range(5):
        log.append(
            actor_zone="ZONE_3_EXECUTION",
            actor_id="tester",
            event_type="trade.event",
            entity_type="order",
            entity_id=f"ord-{i}",
            payload={"step": i, "amount": f"{10 * i}.00"},
        )
    ok, last_seq = log.verify_chain()
    assert ok is True
    assert last_seq == 5

    log._entries[tamper_idx].payload["amount"] = "99999.00"
    ok_after, broken_seq = log.verify_chain()
    assert ok_after is False
    assert broken_seq == tamper_idx + 1


def test_empty_audit_log_verifies_at_seq_zero() -> None:
    log = InMemoryAuditLog()
    assert log.verify_chain() == (True, 0)
