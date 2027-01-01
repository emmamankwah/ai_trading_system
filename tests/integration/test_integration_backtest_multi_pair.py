"""Integration test: deterministic $50 demo trade runner executes cleanly end-to-end."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from app.execution.demo_trade_runner import DemoTradeRunner


def test_demo_trade_runner_produces_verified_report(tmp_path: Path) -> None:
    report = DemoTradeRunner().run(
        model_dir=tmp_path / "models",
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    assert report.data_class == "DEMO_DATA"
    assert report.execution_mode.value == "paper_sim"
    assert report.risk_audit.risk_budget_usd == Decimal("50.00")
    assert report.audit_chain_verified is True
    assert report.ai_trace.evaluator_id != report.ai_trace.strategy_id
