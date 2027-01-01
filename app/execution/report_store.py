"""Bounded in-memory + JSON-loadable TradeReportStore for executed demo trade reports."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from uuid import UUID

from app.domain.trade_report import TradeExecutionReportDTO


class TradeReportStore:
    """Stores completed TradeExecutionReportDTO entries indexed by correlation_id."""

    def __init__(self, max_items: int = 200) -> None:
        self._order: deque[UUID] = deque(maxlen=max_items)
        self._by_corr: dict[UUID, TradeExecutionReportDTO] = {}

    def record(self, report: TradeExecutionReportDTO) -> None:
        if report.correlation_id not in self._by_corr:
            if len(self._order) == self._order.maxlen:
                evicted = self._order.popleft()
                self._by_corr.pop(evicted, None)
            self._order.append(report.correlation_id)
        self._by_corr[report.correlation_id] = report

    def get(self, correlation_id: UUID) -> TradeExecutionReportDTO | None:
        return self._by_corr.get(correlation_id)

    def latest(self) -> TradeExecutionReportDTO | None:
        if not self._order:
            return None
        return self._by_corr.get(self._order[-1])

    def list_recent(self, limit: int = 50) -> list[TradeExecutionReportDTO]:
        out: list[TradeExecutionReportDTO] = []
        for cid in reversed(self._order):
            rep = self._by_corr.get(cid)
            if rep is not None:
                out.append(rep)
            if len(out) >= limit:
                break
        return out

    def load_json_file(self, path: Path) -> TradeExecutionReportDTO | None:
        if not path.exists():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        report = TradeExecutionReportDTO.model_validate(raw)
        self.record(report)
        return report

    @staticmethod
    def save_json_file(report: TradeExecutionReportDTO, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return path

    @property
    def count(self) -> int:
        return len(self._by_corr)
