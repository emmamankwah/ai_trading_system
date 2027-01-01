"""Property invariants for TransactionCostModel monotonicity and exact additivity."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.domain.enums import Side
from app.execution.cost_model import TransactionCostModel


@pytest.mark.parametrize("lots", ["0.01", "0.10", "0.30", "1.00"])
@pytest.mark.parametrize("spread", ["0.4", "0.8", "1.5", "2.0"])
def test_cost_total_equals_itemized_components(lots: str, spread: str) -> None:
    bd = TransactionCostModel.calculate(
        lots=Decimal(lots),
        spread_pips=Decimal(spread),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("7.00"),
        side=Side.BUY,
        opened_at_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
        closed_at_utc=datetime(2026, 10, 5, 17, 0, tzinfo=UTC),
    )
    expected = bd.spread_cost_usd + bd.slippage_cost_usd + bd.commission_usd - bd.swap_usd
    assert bd.total_costs_usd == expected
    assert bd.total_costs_usd > Decimal("0")


def test_cost_increases_monotonically_with_spread_and_volume() -> None:
    low = TransactionCostModel.calculate(
        lots=Decimal("0.10"),
        spread_pips=Decimal("0.5"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
    )
    high_spread = TransactionCostModel.calculate(
        lots=Decimal("0.10"),
        spread_pips=Decimal("1.5"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
    )
    high_vol = TransactionCostModel.calculate(
        lots=Decimal("0.30"),
        spread_pips=Decimal("0.5"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
    )
    assert high_spread.total_costs_usd > low.total_costs_usd
    assert high_vol.total_costs_usd > low.total_costs_usd
