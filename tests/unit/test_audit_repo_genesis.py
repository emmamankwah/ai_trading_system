"""Unit test verifying PostgresAuditLog genesis prev_hash linkage detection."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.db.audit_repo import PostgresAuditLog


@pytest.mark.unit
def test_postgres_audit_log_detects_broken_prev_hash_link() -> None:
    now = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
    repo = PostgresAuditLog(session_maker=None)  # type: ignore[arg-type]
    row = repo.build_orm_row(
        actor_zone="ZONE_3_RISK",
        actor_id="risk_engine",
        event_type="risk.verdict.issued",
        entity_type="risk_decision",
        entity_id="d1",
        payload={},
        prev_hash="f" * 64,
        occurred_at_utc=now,
    )
    ok, bad_idx = PostgresAuditLog.verify_rows([row])
    assert ok is False and bad_idx == 0
