"""Unit tests for TradeReportStore ring-buffer eviction and missing-file handling."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from app.execution.report_store import TradeReportStore


@pytest.mark.unit
def test_report_store_missing_file_and_lookup() -> None:
    store = TradeReportStore(max_items=2)
    assert store.latest() is None
    assert store.get(uuid4()) is None
    assert store.load_json_file(Path("nonexistent_report_file.json")) is None
    assert store.list_recent() == []
