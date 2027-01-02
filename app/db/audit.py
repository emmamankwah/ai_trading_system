"""Append-only in-memory and audit-chain verifier repositories."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from app.core.crypto import compute_audit_hash
from app.domain.api_models import AuditEventResponse

GENESIS_HASH = "0" * 64


class AuditLogProtocol(Protocol):
    """Contract shared by InMemoryAuditLog and PersistentAuditLog."""

    def append(
        self,
        *,
        actor_zone: str,
        actor_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
        occurred_at_utc: datetime | None = None,
    ) -> AuditEventResponse: ...

    def list_events(
        self, *, correlation_id: str | None = None, limit: int = 50
    ) -> list[AuditEventResponse]: ...

    def verify_chain(self) -> tuple[bool, int | None]: ...


class InMemoryAuditLog:
    """Append-only SHA-256 hash-chained audit log (mirrors PostgreSQL `audit_log`)."""

    def __init__(self) -> None:
        self._entries: list[AuditEventResponse] = []

    def append(
        self,
        *,
        actor_zone: str,
        actor_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
        occurred_at_utc: datetime | None = None,
    ) -> AuditEventResponse:
        ts = occurred_at_utc or datetime.now(UTC)
        seq_id = len(self._entries) + 1
        event_id = str(uuid4())
        prev_hash = self._entries[-1].record_hash if self._entries else GENESIS_HASH
        record_body = {
            "seq_id": seq_id,
            "event_id": event_id,
            "occurred_at_utc": ts.isoformat(),
            "actor_zone": actor_zone,
            "actor_id": actor_id,
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "correlation_id": correlation_id,
            "payload": payload,
        }
        record_hash = compute_audit_hash(prev_hash, record_body)
        entry = AuditEventResponse(
            seq_id=seq_id,
            event_id=event_id,
            occurred_at_utc=ts,
            actor_zone=actor_zone,
            actor_id=actor_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            correlation_id=correlation_id,
            payload=dict(payload),
            record_hash=record_hash,
        )
        self._entries.append(entry)
        return entry

    def list_events(
        self, *, correlation_id: str | None = None, limit: int = 50
    ) -> list[AuditEventResponse]:
        items = self._entries
        if correlation_id is not None:
            items = [e for e in items if e.correlation_id == correlation_id]
        return list(reversed(items))[:limit]

    def verify_chain(self) -> tuple[bool, int | None]:
        """Verify SHA-256 continuity across all entries.

        Returns `(True, last_seq)` when intact or `(False, broken_seq)` on tamper.
        """
        prev_hash = GENESIS_HASH
        for entry in self._entries:
            record_body = {
                "seq_id": entry.seq_id,
                "event_id": entry.event_id,
                "occurred_at_utc": entry.occurred_at_utc.isoformat(),
                "actor_zone": entry.actor_zone,
                "actor_id": entry.actor_id,
                "event_type": entry.event_type,
                "entity_type": entry.entity_type,
                "entity_id": entry.entity_id,
                "correlation_id": entry.correlation_id,
                "payload": entry.payload,
            }
            expected = compute_audit_hash(prev_hash, record_body)
            if entry.record_hash != expected:
                return False, entry.seq_id
            prev_hash = entry.record_hash
        return True, (self._entries[-1].seq_id if self._entries else 0)
