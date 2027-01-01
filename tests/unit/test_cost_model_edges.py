"""Unit tests for TransactionCostModel multi-night and short swap credits."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Side
from app.execution.cost_model import TransactionCostModel


@pytest.mark.unit
def test_cost_model_short_swap_credit_reduces_total_costs() -> None:
    opened = datetime(2026, 10, 5, 10, 0, tzinfo=UTC)  # Monday
    closed = opened + timedelta(days=2)
    costs = TransactionCostModel.calculate(
        lots=Decimal("0.50"),
        spread_pips=Decimal("0.8"),
        slippage_pips=Decimal("0.0"),
        pip_value_per_std_lot=Decimal("10.00"),
        side=Side.SELL,
        opened_at_utc=opened,
        closed_at_utc=closed,
    )
    assert costs.swap_usd == Decimal("0.40")
    assert costs.total_costs_usd == Decimal("7.10")
