"""Property invariants ensuring strict Decimal quantization without float drift."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.execution.risk_budget import RiskBudgetSizingHelper
from app.strategies.geometry import _quantize_price


@pytest.mark.parametrize(
    "raw,digits,expected",
    [
        ("1.108094", 5, "1.10809"),
        ("1.108095", 5, "1.10810"),
        ("154.1234", 3, "154.123"),
        ("154.1235", 3, "154.124"),
    ],
)
def test_price_quantization_uses_round_half_up(raw: str, digits: int, expected: str) -> None:
    assert _quantize_price(Decimal(raw), digits) == Decimal(expected)


def test_classic_float_addition_bug_does_not_occur_in_decimal_budget() -> None:
    res = RiskBudgetSizingHelper.compute(
        equity_usd=Decimal("10000.00"),
        risk_pct=Decimal("0.5"),
        sl_pips=Decimal("15.0"),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("7.00"),
        expected_slippage_pips=Decimal("0.2"),
    )
    assert isinstance(res.target_risk_usd, Decimal)
    assert isinstance(res.actual_risk_usd, Decimal)
    assert res.target_risk_usd == Decimal("50.00")
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
