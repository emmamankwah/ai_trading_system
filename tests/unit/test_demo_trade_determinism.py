"""Regression test proving DemoTradeRunner produces deterministic PnL and sizing."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.execution.demo_trade_runner import DemoTradeRunner


@pytest.mark.integration
def test_demo_trade_runner_is_deterministic_across_runs(tmp_path: Path) -> None:
    r1 = DemoTradeRunner().run(sentinel_path=tmp_path / "LOCK1")
    r2 = DemoTradeRunner().run(sentinel_path=tmp_path / "LOCK2")

    assert r1.volume_lots == r2.volume_lots
    assert r1.entry_price == r2.entry_price
    assert r1.exit_price == r2.exit_price
    assert r1.gross_pnl_usd == r2.gross_pnl_usd
    assert r1.total_costs_usd == r2.total_costs_usd
    assert r1.net_pnl_usd == r2.net_pnl_usd
    assert r1.ai_trace.ml_model_sha256 == r2.ai_trace.ml_model_sha256
