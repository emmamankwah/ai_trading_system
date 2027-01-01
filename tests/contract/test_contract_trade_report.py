"""Contract test: TradeExecutionReportDTO parses committed first_trade_telemetry.json."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from app.domain.trade_report import TradeExecutionReportDTO


def test_trade_execution_report_matches_persisted_artifact() -> None:
    path = Path("data/reports/first_trade_telemetry.json")
    raw = path.read_text(encoding="utf-8")
    report = TradeExecutionReportDTO.model_validate_json(raw)
    assert report.data_class == "DEMO_DATA"
    assert report.symbol == "EURUSD"
    assert report.volume_lots == Decimal("0.30")
    assert report.risk_audit.risk_budget_usd == Decimal("50.00")
    assert report.net_pnl_usd == Decimal("84.30")
    assert report.audit_chain_verified is True
