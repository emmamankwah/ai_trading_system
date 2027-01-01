"""Property invariants for exact Decimal position sizing and ROUND_FLOOR guarantees."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.execution.risk_budget import RiskBudgetSizingHelper
from app.risk.sizing import compute_position_size_lots


@pytest.mark.parametrize("equity", ["1000.00", "5000.00", "10000.00", "25000.00", "100000.00"])
@pytest.mark.parametrize("risk_pct", ["0.25", "0.50", "1.00"])
@pytest.mark.parametrize("sl_pips", ["10.0", "15.0", "25.0", "50.0", "100.0"])
def test_sizing_never_exceeds_risk_budget_and_respects_lot_step(
    equity: str, risk_pct: str, sl_pips: str
) -> None:
    eq = Decimal(equity)
    rp = Decimal(risk_pct)
    sl = Decimal(sl_pips)
    pip_val = Decimal("10.00")
    slip = Decimal("0.5")
    comm = Decimal("7.00")
    step = Decimal("0.01")

    lots = compute_position_size_lots(
        equity=eq,
        risk_pct=rp,
        sl_pips=sl,
        pip_value_per_std_lot=pip_val,
        lot_step=step,
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        expected_slippage_pips=slip,
        round_trip_commission_per_lot=comm,
    )
    budget = eq * (rp / Decimal("100"))
    loss_per_lot = (sl + slip) * pip_val + comm
    assert lots >= Decimal("0")
    assert lots <= Decimal("10.00")
    assert lots % step == Decimal("0")
    assert lots * loss_per_lot <= budget


@pytest.mark.parametrize("sl_pips", ["12.0", "15.0", "20.0", "40.0"])
def test_risk_budget_helper_actual_risk_never_exceeds_target(sl_pips: str) -> None:
    res = RiskBudgetSizingHelper.compute(
        equity_usd=Decimal("10000.00"),
        risk_pct=Decimal("0.5"),
        sl_pips=Decimal(sl_pips),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("7.00"),
        expected_slippage_pips=Decimal("0.3"),
    )
    assert res.target_risk_usd == Decimal("50.00")
    assert res.actual_risk_usd <= res.target_risk_usd
    assert res.approved_lots % Decimal("0.01") == Decimal("0")


def test_sizing_returns_zero_on_non_positive_inputs() -> None:
    for bad_eq in (Decimal("0"), Decimal("-100")):
        assert (
            compute_position_size_lots(
                equity=bad_eq,
                risk_pct=Decimal("0.5"),
                sl_pips=Decimal("15"),
                pip_value_per_std_lot=Decimal("10"),
                lot_step=Decimal("0.01"),
                min_lot=Decimal("0.01"),
                max_lot=Decimal("10"),
            )
            == Decimal("0")
        )
