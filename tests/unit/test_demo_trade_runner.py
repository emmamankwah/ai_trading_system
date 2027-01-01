"""Unit tests for DemoTradeRunner verifying exact $50 risk budget and full trace."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.execution.demo_trade_runner import DemoTradeRunner, DemoTradeScenarioConfig


@pytest.mark.integration
def test_demo_trade_runner_executes_50_dollar_risk_trade(tmp_path: Path) -> None:
    runner = DemoTradeRunner(DemoTradeScenarioConfig())
    out_json = tmp_path / "report.json"
    report = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=tmp_path / "models",
        output_json_path=out_json,
    )
    assert out_json.exists()
    assert report.symbol == "EURUSD"
    assert report.data_class == "DEMO_DATA"
    assert report.risk_audit.risk_budget_usd == Decimal("50.00")
    assert report.ai_trace.evaluator_id != report.ai_trace.strategy_id
    assert report.ai_trace.evaluator_verdict == "PASS"
    assert report.audit_chain_verified is True
    assert report.balance_after_usd == report.balance_before_usd + report.net_pnl_usd
