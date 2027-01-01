"""Unit tests verifying first_trade_telemetry.json parses cleanly into TradeExecutionReportDTO."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.domain.trade_report import TradeExecutionReportDTO
from app.execution.report_store import TradeReportStore
from app.ml.registry import ModelRegistry


@pytest.mark.unit
def test_first_trade_telemetry_validates_schema_and_50_dollar_budget() -> None:
    report = TradeReportStore().load_json_file(Path("data/reports/first_trade_telemetry.json"))
    assert isinstance(report, TradeExecutionReportDTO)
    assert report.data_class == "DEMO_DATA"
    assert report.execution_mode.value == "paper_sim"
    assert report.risk_audit.risk_budget_usd == Decimal("50.00")
    assert report.risk_audit.risk_per_trade_pct == Decimal("0.5")


@pytest.mark.unit
def test_first_trade_enforces_no_self_approval_and_audit_integrity() -> None:
    report = TradeReportStore().load_json_file(Path("data/reports/first_trade_telemetry.json"))
    assert report is not None
    assert report.ai_trace.evaluator_id != report.ai_trace.strategy_id
    assert report.ai_trace.evaluator_verdict == "PASS"
    assert report.audit_chain_verified is True
    assert len(report.audit_last_record_hash) == 64
    assert report.balance_after_usd == report.balance_before_usd + report.net_pnl_usd
    assert report.net_pnl_usd == report.gross_pnl_usd - report.total_costs_usd


@pytest.mark.security
def test_first_trade_ml_artifact_passes_sha256_verification() -> None:
    report = TradeReportStore().load_json_file(Path("data/reports/first_trade_telemetry.json"))
    assert report is not None
    model_path = Path("data/models/eurusd_m15_dir__v1.0.0.json")
    artifact = ModelRegistry().load_verified(model_path)
    assert artifact.metadata.artifact_sha256 == report.ai_trace.ml_model_sha256
