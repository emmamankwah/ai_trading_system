"""Integration test: end-to-end matrix verifying balance conservation across demo trade."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from app.execution.demo_trade_runner import DemoTradeRunner


def test_first_trade_balance_and_pnl_reconciliation_matrix(tmp_path: Path) -> None:
    report = DemoTradeRunner().run(
        model_dir=tmp_path / "models",
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    expected_net = report.gross_pnl_usd - report.total_costs_usd
    assert report.net_pnl_usd == expected_net
    assert report.balance_after_usd == report.balance_before_usd + report.net_pnl_usd
    assert report.risk_audit.token_ttl_seconds <= 5
    assert all(check.passed is True for check in report.risk_audit.rule_checks)
    assert report.spread_cost_usd + report.slippage_cost_usd + report.commission_usd - (
        report.swap_usd
    ) == report.total_costs_usd
    assert report.volume_lots > Decimal("0")
