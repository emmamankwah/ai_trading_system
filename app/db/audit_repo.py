"""Hash-chained append-only AuditLog ORM adapter matching InMemoryAuditLog invariants."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AuditLogORM

_GENESIS_HASH = "0" * 64


def compute_audit_record_hash(
    *,
    event_id: str,
    occurred_at_iso: str,
    actor_zone: str,
    actor_id: str,
    event_type: str,
    entity_type: str,
    entity_id: str,
    correlation_id: str | None,
    payload: dict[str, Any],
    prev_hash: str,
) -> str:
    canonical = json.dumps(
        {
            "event_id": event_id,
            "occurred_at_utc": occurred_at_iso,
            "actor_zone": actor_zone,
            "actor_id": actor_id,
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "correlation_id": correlation_id,
            "payload": payload,
            "prev_hash": prev_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class PostgresAuditLog:
    """Append-only SHA-256 hash-chained audit repository for PostgreSQL 16."""

    def __init__(self, session_maker: async_sessionmaker[AsyncSession]) -> None:
        self._session_maker = session_maker

    def build_orm_row(
        self,
        *,
        actor_zone: str,
        actor_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
        prev_hash: str = _GENESIS_HASH,
        correlation_id: str | None = None,
        occurred_at_utc: datetime | None = None,
    ) -> AuditLogORM:
        event_id = str(uuid4())
        ts = (occurred_at_utc or datetime.now(UTC)).astimezone(UTC)
        digest = compute_audit_record_hash(
            event_id=event_id,
            occurred_at_iso=ts.isoformat(),
            actor_zone=actor_zone,
            actor_id=actor_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            correlation_id=correlation_id,
            payload=payload,
            prev_hash=prev_hash,
        )
        return AuditLogORM(
            event_id=event_id,
            occurred_at_utc=ts,
            actor_zone=actor_zone,
            actor_id=actor_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            correlation_id=correlation_id,
            payload_jsonb=payload,
            prev_hash=prev_hash,
            record_hash=digest,
        )

    async def append(
        self,
        *,
        actor_zone: str,
        actor_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
    ) -> AuditLogORM:
        async with self._session_maker() as session:
            last = await session.scalar(
                select(AuditLogORM).order_by(AuditLogORM.seq_id.desc()).limit(1)
            )
            prev_hash = last.record_hash if last is not None else _GENESIS_HASH
            row = self.build_orm_row(
                actor_zone=actor_zone,
                actor_id=actor_id,
                event_type=event_type,
                entity_type=entity_type,
                entity_id=entity_id,
                payload=payload,
                prev_hash=prev_hash,
                correlation_id=correlation_id,
            )
            session.add(row)
            await session.commit()
            return row

    @staticmethod
    def verify_rows(rows: list[AuditLogORM]) -> tuple[bool, int | None]:
        prev = _GENESIS_HASH
        for idx, row in enumerate(rows):
            if row.prev_hash != prev:
                return False, idx
            expected = compute_audit_record_hash(
                event_id=row.event_id,
                occurred_at_iso=row.occurred_at_utc.astimezone(UTC).isoformat(),
                actor_zone=row.actor_zone,
                actor_id=row.actor_id,
                event_type=row.event_type,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                correlation_id=row.correlation_id,
                payload=row.payload_jsonb,
                prev_hash=row.prev_hash,
            )
            if row.record_hash != expected:
                return False, idx
            prev = row.record_hash
        return True, None
