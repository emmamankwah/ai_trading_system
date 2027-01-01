"""Unit tests verifying RiskBudgetSizingHelper boundary and rejection math."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.execution.risk_budget import RiskBudgetSizingHelper


@pytest.mark.unit
def test_risk_budget_sizing_floors_and_rejects_below_min_lot() -> None:
    tiny = RiskBudgetSizingHelper.compute(
        equity_usd=Decimal("100.00"),
        risk_pct=Decimal("0.5"),
        sl_pips=Decimal("50.0"),
        pip_value_per_std_lot=Decimal("10.00"),
    )
    assert tiny.approved_lots == Decimal("0.00")
    assert tiny.actual_risk_usd == Decimal("0.00")

    with pytest.raises(ValueError):
        RiskBudgetSizingHelper.compute(
            equity_usd=Decimal("0"),
            risk_pct=Decimal("0.5"),
            sl_pips=Decimal("20"),
            pip_value_per_std_lot=Decimal("10"),
        )
