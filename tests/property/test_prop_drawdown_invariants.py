"""Property invariants for drawdown percentages in PortfolioManager snapshots."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.enums import ExecutionMode, Side
from app.domain.portfolio import PositionDTO
from app.portfolio.manager import PortfolioManager


@pytest.mark.parametrize("loss_usd", ["0.00", "50.00", "200.00", "450.00", "850.00"])
def test_drawdown_percentages_are_non_negative_and_monotonic(loss_usd: str) -> None:
    pm = PortfolioManager(
        initial_balance=Decimal("10000.00"), execution_mode=ExecutionMode.PAPER_SIM
    )
    pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.10000"),
        current_sl=Decimal("1.09500"),
        current_tp=Decimal("1.11000"),
        opened_at_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
    )
    pm.open_position(pos)
    pm.close_position(
        pos.position_id,
        exit_price=Decimal("1.09900"),
        gross_pnl=-Decimal(loss_usd),
        close_reason="stop_loss",
        closed_at_utc=datetime(2026, 10, 5, 14, 30, tzinfo=UTC),
    )
    snap = pm.snapshot(now_utc=datetime(2026, 10, 5, 14, 31, tzinfo=UTC))
    expected_dd = (Decimal(loss_usd) / Decimal("10000.00")) * Decimal("100")
    assert snap.daily_dd_pct >= Decimal("0")
    assert snap.weekly_dd_pct >= Decimal("0")
    assert snap.max_dd_pct >= Decimal("0")
    assert snap.daily_dd_pct == expected_dd.quantize(Decimal("0.01"))
    assert snap.balance == Decimal("10000.00") - Decimal(loss_usd)
