"""In-memory AlertManager tracking INFO/WARNING/CRITICAL alerts and operator acknowledgements."""

from __future__ import annotations

from collections import deque
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from app.domain.api_models import AlertItemDTO


class AlertManager:
    """Bounded alert store powering /api/v1/alerts and dashboard alert badges."""

    def __init__(self, max_items: int = 200) -> None:
        self._order: deque[str] = deque(maxlen=max_items)
        self._items: dict[str, AlertItemDTO] = {}

    def emit(
        self,
        *,
        severity: Literal["INFO", "WARNING", "CRITICAL"],
        code: str,
        message: str,
        correlation_id: str | None = None,
        now_utc: datetime | None = None,
    ) -> AlertItemDTO:
        aid = str(uuid4())
        alert = AlertItemDTO(
            id=aid,
            severity=severity,
            code=code,
            message=message,
            correlation_id=correlation_id,
            created_at_utc=(now_utc or datetime.now(UTC)).astimezone(UTC),
        )
        if len(self._order) == self._order.maxlen:
            evicted = self._order.popleft()
            self._items.pop(evicted, None)
        self._order.append(aid)
        self._items[aid] = alert
        return alert

    def acknowledge(
        self, alert_id: str, *, actor_id: str, now_utc: datetime | None = None
    ) -> AlertItemDTO | None:
        existing = self._items.get(alert_id)
        if existing is None:
            return None
        updated = existing.model_copy(
            update={
                "acked_at_utc": (now_utc or datetime.now(UTC)).astimezone(UTC),
                "acked_by": actor_id,
            }
        )
        self._items[alert_id] = updated
        return updated

    def list_alerts(self, *, limit: int = 25, unacked_only: bool = False) -> list[AlertItemDTO]:
        out: list[AlertItemDTO] = []
        for aid in reversed(self._order):
            item = self._items.get(aid)
            if item is None:
                continue
            if unacked_only and item.acked_at_utc is not None:
                continue
            out.append(item)
            if len(out) >= limit:
                break
        return out

    @property
    def unacked_count(self) -> int:
        return sum(1 for item in self._items.values() if item.acked_at_utc is None)
