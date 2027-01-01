"""Unit tests for NY 17:00 daily anchor rollover and independent weekly DD tracking."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.domain.enums import ExecutionMode
from app.portfolio.manager import PortfolioManager


@pytest.mark.unit
def test_portfolio_ny_daily_and_weekly_anchor_rollovers() -> None:
    pm = PortfolioManager(
        initial_balance=Decimal("10000.00"), execution_mode=ExecutionMode.PAPER_SIM
    )
    # Monday 15:00 UTC (11:00 NY EDT)
    mon = datetime(2026, 10, 5, 15, 0, tzinfo=UTC)
    pm.roll_anchors_if_needed(mon)

    # Simulate -$150 loss within Monday
    pm._balance = Decimal("9850.00")
    snap_mon = pm.snapshot(now_utc=mon)
    assert snap_mon.daily_dd_pct == Decimal("1.5")
    assert snap_mon.weekly_dd_pct == Decimal("1.5")

    # Advance to Tuesday 22:00 UTC (18:00 NY EDT -> past 17:00 NY daily rollover)
    tue = datetime(2026, 10, 6, 22, 0, tzinfo=UTC)
    pm.roll_anchors_if_needed(tue)
    snap_tue = pm.snapshot(now_utc=tue)
    assert snap_tue.daily_dd_pct == Decimal("0")  # daily anchor reset!
    assert snap_tue.weekly_dd_pct == Decimal("1.5")  # weekly still remembers Monday loss!

    metrics = pm.summary_metrics(now_utc=tue)
    assert metrics["balance"] == "9850.00"
    assert metrics["weekly_dd_pct"] == "1.5000"
