"""Tests verifying OrderManager and DemoTradeRunner persist trading lifecycle records."""

from __future__ import annotations

from pathlib import Path

from app.db.audit import InMemoryAuditLog
from app.db.trading_repo import InMemoryTradingRepository
from app.execution.demo_trade_runner import DemoTradeRunner, DemoTradeScenarioConfig


def test_demo_trade_runner_persists_full_lifecycle_to_trading_repo(tmp_path: Path) -> None:
    repo = InMemoryTradingRepository()
    audit = InMemoryAuditLog()
    runner = DemoTradeRunner(DemoTradeScenarioConfig())

    report = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=Path("data/models"),
        audit_log=audit,
        trading_repo=repo,
    )

    assert len(repo.proposals) == 1
    assert len(repo.evaluations) == 1
    assert len(repo.decisions) == 1
    assert len(repo.orders) == 1
    assert len(repo.fills) == 1
    assert len(repo.positions) == 1
    # Two snapshots: one after opening, one after closing
    assert len(repo.snapshots) == 2

    saved_pos = next(iter(repo.positions.values()))
    assert saved_pos.status == "CLOSED"
    assert saved_pos.realized_pnl == report.gross_pnl_usd
    assert saved_pos.close_reason == "take_profit"
    assert audit.verify_chain()[0] is True
