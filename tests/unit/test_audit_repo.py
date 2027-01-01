"""Unit tests for PostgresAuditLog hash chaining and tamper detection."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.db.audit_repo import PostgresAuditLog


@pytest.mark.unit
def test_postgres_audit_log_hash_chain_detects_tampering() -> None:
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
    repo = PostgresAuditLog(session_maker=None)  # type: ignore[arg-type]
    r1 = repo.build_orm_row(
        actor_zone="ZONE_3_RISK",
        actor_id="risk_engine",
        event_type="risk.verdict.issued",
        entity_type="risk_decision",
        entity_id="d1",
        payload={"verdict": "APPROVED"},
        occurred_at_utc=now,
    )
    r2 = repo.build_orm_row(
        actor_zone="ZONE_3_EXECUTION",
        actor_id="order_manager",
        event_type="execution.order.updated",
        entity_type="order",
        entity_id="o1",
        payload={"status": "FILLED"},
        prev_hash=r1.record_hash,
        occurred_at_utc=now,
    )
    assert PostgresAuditLog.verify_rows([r1, r2]) == (True, None)

    r1.payload_jsonb = {"verdict": "TAMPERED"}
    ok, bad_idx = PostgresAuditLog.verify_rows([r1, r2])
    assert ok is False and bad_idx == 0
