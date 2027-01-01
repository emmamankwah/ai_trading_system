"""Unit test verifying TransactionCostModel triple-Wednesday swap multiplier math."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Side
from app.execution.cost_model import TransactionCostModel


@pytest.mark.unit
def test_cost_model_triple_wednesday_swap_multiplier() -> None:
    wed = datetime(2026, 10, 7, 14, 0, tzinfo=UTC)  # Wednesday
    thu = wed + timedelta(days=1)
    c_wed = TransactionCostModel.calculate(
        lots=Decimal("1.00"),
        spread_pips=Decimal("0.0"),
        slippage_pips=Decimal("0.0"),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("0.00"),
        side=Side.BUY,
        opened_at_utc=wed,
        closed_at_utc=thu,
    )
    assert c_wed.swap_usd == Decimal("-7.50")  # 3x daily -2.50
    assert c_wed.total_costs_usd == Decimal("7.50")
