"""Bounded in-memory SignalRegistry storing recent HybridSignalDTOs by correlation_id."""

from __future__ import annotations

from collections import deque
from uuid import UUID

from app.domain.strategy import HybridSignalDTO


class SignalRegistry:
    """Stores recent hybrid signals for API inspection and UI live feeds."""

    def __init__(self, max_items: int = 500) -> None:
        self._order: deque[UUID] = deque(maxlen=max_items)
        self._by_id: dict[UUID, HybridSignalDTO] = {}

    def record(self, signal: HybridSignalDTO) -> None:
        if signal.correlation_id not in self._by_id:
            if len(self._order) == self._order.maxlen:
                evicted = self._order.popleft()
                self._by_id.pop(evicted, None)
            self._order.append(signal.correlation_id)
        self._by_id[signal.correlation_id] = signal

    def update(self, signal: HybridSignalDTO) -> None:
        self.record(signal)

    def get(self, correlation_id: UUID) -> HybridSignalDTO | None:
        return self._by_id.get(correlation_id)

    def list_recent(
        self,
        *,
        symbol: str | None = None,
        action: str | None = None,
        limit: int = 50,
    ) -> list[HybridSignalDTO]:
        out: list[HybridSignalDTO] = []
        for cid in reversed(self._order):
            sig = self._by_id.get(cid)
            if sig is None:
                continue
            if symbol and sig.symbol != symbol:
                continue
            if action and sig.action != action:
                continue
            out.append(sig)
            if len(out) >= limit:
                break
        return out

    @property
    def count(self) -> int:
        return len(self._by_id)
