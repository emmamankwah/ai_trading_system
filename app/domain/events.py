"""Canonical JSON EventEnvelope and domain errors (Mission 001 §3.2)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import ExecutionMode


class DomainError(Exception):
    """Base error for domain invariant violations."""


class SafetyInvariantError(DomainError):
    """Raised when a non-negotiable trading safety invariant is violated."""


class InvalidTransitionError(DomainError):
    """Raised on an illegal state-machine transition."""


class EventEnvelope[PayloadT](BaseModel):
    """Versioned event envelope shared across EventBus topics."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: UUID = Field(default_factory=uuid4)
    schema_version: str = "1.0.0"
    event_type: str
    correlation_id: UUID = Field(default_factory=uuid4)
    causation_id: UUID | None = None
    idempotency_key: str
    source_service: str
    execution_mode: ExecutionMode
    occurred_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    published_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: PayloadT
