"""Pure-Decimal helper computing exact USD risk-budget sizing (e.g. $50.00 risk)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal


@dataclass(frozen=True)
class RiskBudgetSizingResult:
    """Detailed exact-Decimal breakdown of risk-budget position sizing."""

    equity_usd: Decimal
    risk_pct: Decimal
    target_risk_usd: Decimal
    sl_pips: Decimal
    pip_value_per_std_lot: Decimal
    loss_per_std_lot_usd: Decimal
    approved_lots: Decimal
    actual_risk_usd: Decimal
    effective_leverage: Decimal


class RiskBudgetSizingHelper:
    """Verifies rounded-floor lot sizing never exceeds the target USD risk budget."""

    @staticmethod
    def compute(
        *,
        equity_usd: Decimal,
        risk_pct: Decimal,
        sl_pips: Decimal,
        pip_value_per_std_lot: Decimal,
        contract_size: Decimal = Decimal("100000"),
        entry_price: Decimal = Decimal("1.08500"),
        commission_per_lot: Decimal = Decimal("7.00"),
        expected_slippage_pips: Decimal = Decimal("0.0"),
        lot_step: Decimal = Decimal("0.01"),
        min_lot: Decimal = Decimal("0.01"),
        max_lot: Decimal = Decimal("10.00"),
    ) -> RiskBudgetSizingResult:
        if equity_usd <= 0 or risk_pct <= 0 or sl_pips <= 0 or pip_value_per_std_lot <= 0:
            raise ValueError("All sizing inputs must be strictly positive Decimal values")
        target_risk = (equity_usd * (risk_pct / Decimal("100"))).quantize(Decimal("0.01"))
        loss_per_std = ((sl_pips + expected_slippage_pips) * pip_value_per_std_lot) + (
            commission_per_lot
        )
        raw_lots = min(target_risk / loss_per_std, max_lot)
        steps = (raw_lots / lot_step).to_integral_value(rounding=ROUND_FLOOR)
        lots = steps * lot_step
        if lots < min_lot:
            lots = Decimal("0.00")
        actual_risk = (lots * loss_per_std).quantize(Decimal("0.01"))
        eff_lev = (
            ((lots * contract_size) / equity_usd).quantize(Decimal("0.01"))
            if equity_usd > 0
            else Decimal("0.00")
        )
        return RiskBudgetSizingResult(
            equity_usd=equity_usd,
            risk_pct=risk_pct,
            target_risk_usd=target_risk,
            sl_pips=sl_pips,
            pip_value_per_std_lot=pip_value_per_std_lot,
            loss_per_std_lot_usd=loss_per_std.quantize(Decimal("0.01")),
            approved_lots=lots,
            actual_risk_usd=actual_risk,
            effective_leverage=eff_lev,
        )
