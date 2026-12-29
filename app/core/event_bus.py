"""Phase 1 EventBus protocol and in-process AsyncIOEventBus (ADR-001 §4)."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from app.core.logging import get_logger
from app.domain.events import EventEnvelope

logger = get_logger(__name__)

EventHandler = Callable[[EventEnvelope[Any]], Awaitable[None]]


class EventBus(Protocol):
    """Transport-agnostic EventBus protocol (swappable to Redis Streams in Phase 2+)."""

    def subscribe(self, topic: str, handler: EventHandler) -> None: ...

    async def publish(self, event: EventEnvelope[Any]) -> None: ...


class AsyncIOEventBus:
    """In-process async event bus with dead-letter capture."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self._dlq: list[tuple[EventEnvelope[Any], str]] = []
        self._lock = asyncio.Lock()

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        """Register an async handler for a topic."""
        self._subscribers[topic].append(handler)

    async def publish(self, event: EventEnvelope[Any]) -> None:
        """Dispatch an event to all handlers registered on `event.event_type`."""
        handlers = list(self._subscribers.get(event.event_type, ()))
        for handler in handlers:
            try:
                await handler(event)
            except Exception as exc:
                async with self._lock:
                    self._dlq.append((event, f"{type(exc).__name__}: {exc}"))
                logger.error(
                    "EventBus handler failed for topic=%s event_id=%s: %s",
                    event.event_type,
                    event.event_id,
                    exc,
                )

    @property
    def dead_letters(self) -> list[tuple[EventEnvelope[Any], str]]:
        """Return captured failed events for inspection and testing."""
        return list(self._dlq)
