"""Unit tests for Markdown report renderer output completeness."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.execution.report_markdown import TradeReportMarkdownRenderer
from app.execution.report_store import TradeReportStore


@pytest.mark.unit
def test_markdown_renderer_includes_all_required_sections() -> None:
    store = TradeReportStore()
    report = store.load_json_file(Path("data/reports/first_trade_telemetry.json"))
    assert report is not None
    md = TradeReportMarkdownRenderer.render(report)
    assert "Executive Trade Summary" in md
    assert "Market Trend & Technical Snapshot" in md
    assert "How the AI Engine Made Its Decision" in md
    assert "Risk Engine Gates 0–9" in md
    assert "$50.00" in md
    assert report.symbol in md
