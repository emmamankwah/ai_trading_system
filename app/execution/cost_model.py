"""Pure-Decimal transaction cost model (spread, slippage, commission, triple-Wed swap)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.enums import Side


@dataclass(frozen=True)
class CostBreakdown:
    """Itemized transaction costs in account currency (USD)."""

    spread_cost_usd: Decimal
    slippage_cost_usd: Decimal
    commission_usd: Decimal
    swap_usd: Decimal
    total_costs_usd: Decimal


class TransactionCostModel:
    """Computes realistic demo/paper trading costs using pure Decimal arithmetic."""

    @staticmethod
    def calculate(
        *,
        lots: Decimal,
        spread_pips: Decimal,
        slippage_pips: Decimal,
        pip_value_per_std_lot: Decimal,
        commission_per_lot: Decimal = Decimal("7.00"),
        daily_swap_per_lot_long: Decimal = Decimal("-2.50"),
        daily_swap_per_lot_short: Decimal = Decimal("0.40"),
        side: Side = Side.BUY,
        opened_at_utc: datetime | None = None,
        closed_at_utc: datetime | None = None,
    ) -> CostBreakdown:
        spread_cost = (spread_pips * pip_value_per_std_lot * lots).quantize(Decimal("0.01"))
        slippage_cost = (slippage_pips * pip_value_per_std_lot * lots).quantize(Decimal("0.01"))
        commission = (commission_per_lot * lots).quantize(Decimal("0.01"))

        swap = Decimal("0.00")
        if opened_at_utc is not None and closed_at_utc is not None:
            nights = max(0, (closed_at_utc.date() - opened_at_utc.date()).days)
            if nights > 0:
                rate = daily_swap_per_lot_long if side == Side.BUY else daily_swap_per_lot_short
                multiplier = nights + (2 if opened_at_utc.weekday() == 2 else 0)
                swap = (rate * lots * Decimal(multiplier)).quantize(Decimal("0.01"))

        total = (spread_cost + slippage_cost + commission - swap).quantize(Decimal("0.01"))
        return CostBreakdown(
            spread_cost_usd=spread_cost,
            slippage_cost_usd=slippage_cost,
            commission_usd=commission,
            swap_usd=swap,
            total_costs_usd=total,
        )
