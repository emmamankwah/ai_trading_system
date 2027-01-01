"""Contract test: PortfolioSnapshotDTO JSON round-trip preserves Decimal precision."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.domain.enums import ExecutionMode
from app.domain.portfolio import PortfolioSnapshotDTO


def test_portfolio_snapshot_contract_round_trip() -> None:
    snap = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.PAPER_SIM,
        balance=Decimal("10084.30"),
        equity=Decimal("10084.30"),
        margin_used=Decimal("0.00"),
        free_margin=Decimal("10084.30"),
        floating_pnl=Decimal("0.00"),
        daily_pnl=Decimal("84.30"),
        daily_start_equity=Decimal("10000.00"),
        peak_equity=Decimal("10084.30"),
        daily_dd_pct=Decimal("0.00"),
        weekly_dd_pct=Decimal("0.00"),
        max_dd_pct=Decimal("0.00"),
        open_positions_count=0,
        captured_at_utc=datetime(2026, 10, 5, 17, 0, tzinfo=UTC),
    )
    restored = PortfolioSnapshotDTO.model_validate_json(snap.model_dump_json())
    assert restored == snap
    assert isinstance(restored.balance, Decimal)
