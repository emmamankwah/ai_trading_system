"""Hash-chained append-only AuditLog ORM adapter matching InMemoryAuditLog invariants."""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AuditLogORM
from app.db.writer import AsyncDbWriter
from app.domain.api_models import AuditEventResponse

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


class PersistentAuditLog:
    """Thread-safe, PostgreSQL-backed append-only SHA-256 hash-chained audit log.

    Provides the exact synchronous interface of `InMemoryAuditLog` (`append`,
    `list_events`, `verify_chain`) while persisting every entry in FIFO order
    to PostgreSQL `audit_log` via `AsyncDbWriter`.
    """

    def __init__(self, database_url: str, *, preload_existing: bool = True) -> None:
        self._writer = AsyncDbWriter(database_url)
        self._lock = threading.Lock()
        self._entries: list[AuditEventResponse] = []
        self._prev_hashes: list[str] = []
        if preload_existing:
            self.preload()

    def preload(self) -> None:
        """Load existing `audit_log` rows from PostgreSQL to resume the hash chain."""
        rows_holder: list[list[AuditLogORM]] = []

        async def _load(sm: async_sessionmaker[AsyncSession]) -> None:
            async with sm() as session:
                result = await session.scalars(
                    select(AuditLogORM).order_by(AuditLogORM.seq_id.asc())
                )
                rows_holder.append(list(result.all()))

        self._writer.execute_sync(_load)
        with self._lock:
            self._entries.clear()
            self._prev_hashes.clear()
            for row in rows_holder[0]:
                self._prev_hashes.append(row.prev_hash)
                self._entries.append(
                    AuditEventResponse(
                        seq_id=row.seq_id,
                        event_id=row.event_id,
                        occurred_at_utc=row.occurred_at_utc.astimezone(UTC),
                        actor_zone=row.actor_zone,
                        actor_id=row.actor_id,
                        event_type=row.event_type,
                        entity_type=row.entity_type,
                        entity_id=row.entity_id,
                        correlation_id=row.correlation_id,
                        payload=dict(row.payload_jsonb),
                        record_hash=row.record_hash,
                    )
                )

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
        with self._lock:
            ts = (occurred_at_utc or datetime.now(UTC)).astimezone(UTC)
            seq_id = (self._entries[-1].seq_id + 1) if self._entries else 1
            event_id = str(uuid4())
            prev_hash = self._entries[-1].record_hash if self._entries else _GENESIS_HASH
            payload_copy = dict(payload)
            digest = compute_audit_record_hash(
                event_id=event_id,
                occurred_at_iso=ts.isoformat(),
                actor_zone=actor_zone,
                actor_id=actor_id,
                event_type=event_type,
                entity_type=entity_type,
                entity_id=entity_id,
                correlation_id=correlation_id,
                payload=payload_copy,
                prev_hash=prev_hash,
            )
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
                payload=payload_copy,
                record_hash=digest,
            )
            self._prev_hashes.append(prev_hash)
            self._entries.append(entry)

            async def _insert(sm: async_sessionmaker[AsyncSession]) -> None:
                async with sm() as session:
                    session.add(
                        AuditLogORM(
                            event_id=event_id,
                            occurred_at_utc=ts,
                            actor_zone=actor_zone,
                            actor_id=actor_id,
                            event_type=event_type,
                            entity_type=entity_type,
                            entity_id=entity_id,
                            correlation_id=correlation_id,
                            payload_jsonb=payload_copy,
                            prev_hash=prev_hash,
                            record_hash=digest,
                        )
                    )
                    await session.commit()

            self._writer.enqueue(_insert)
            return entry

    def list_events(
        self, *, correlation_id: str | None = None, limit: int = 50
    ) -> list[AuditEventResponse]:
        with self._lock:
            items = self._entries
            if correlation_id is not None:
                items = [e for e in items if e.correlation_id == correlation_id]
            return list(reversed(items))[:limit]

    def verify_chain(self) -> tuple[bool, int | None]:
        with self._lock:
            prev = _GENESIS_HASH
            for entry, stored_prev in zip(self._entries, self._prev_hashes, strict=True):
                if stored_prev != prev:
                    return False, entry.seq_id
                expected = compute_audit_record_hash(
                    event_id=entry.event_id,
                    occurred_at_iso=entry.occurred_at_utc.astimezone(UTC).isoformat(),
                    actor_zone=entry.actor_zone,
                    actor_id=entry.actor_id,
                    event_type=entry.event_type,
                    entity_type=entry.entity_type,
                    entity_id=entry.entity_id,
                    correlation_id=entry.correlation_id,
                    payload=entry.payload,
                    prev_hash=prev,
                )
                if entry.record_hash != expected:
                    return False, entry.seq_id
                prev = entry.record_hash
            return True, (self._entries[-1].seq_id if self._entries else 0)

    def flush(self, *, timeout: float = 10.0) -> None:
        self._writer.flush(timeout=timeout)

    def close(self, *, timeout: float = 10.0) -> None:
        self._writer.close(timeout=timeout)
