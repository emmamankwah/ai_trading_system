"""Unit tests for TradeReportStore JSON save/load round-trip fidelity."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.execution.report_store import TradeReportStore


@pytest.mark.unit
def test_report_store_save_and_reload_json_round_trip(tmp_path: Path) -> None:
    store = TradeReportStore()
    report = store.load_json_file(Path("data/reports/first_trade_telemetry.json"))
    assert report is not None
    dest = tmp_path / "copy.json"
    store.save_json_file(report, dest)
    reloaded = TradeReportStore().load_json_file(dest)
    assert reloaded == report
