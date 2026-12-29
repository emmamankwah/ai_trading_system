"""Exact Decimal FX position sizing with mandatory ROUND_FLOOR (Mission 001 §7.2)."""

from __future__ import annotations

from decimal import ROUND_FLOOR, Decimal


def _require_decimal(value: object, name: str) -> Decimal:
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")
    if not value.is_finite():
        raise ValueError(f"{name} must be finite")
    return value


def compute_pip_value_per_std_lot(
    *,
    symbol: str,
    pip_size: Decimal,
    contract_size: Decimal,
    entry_price: Decimal,
    quote_to_account_rate: Decimal | None = None,
) -> Decimal:
    """Compute exact Decimal pip value per standard lot in account currency (USD)."""
    pip_size = _require_decimal(pip_size, "pip_size")
    contract_size = _require_decimal(contract_size, "contract_size")
    entry_price = _require_decimal(entry_price, "entry_price")
    base_val = pip_size * contract_size

    if symbol.endswith("USD"):
        return base_val
    if symbol.startswith("USD"):
        if entry_price <= 0:
            raise ValueError("entry_price must be > 0 for USD-quoted pair")
        return base_val / entry_price
    if quote_to_account_rate is None or quote_to_account_rate <= 0:
        raise ValueError("quote_to_account_rate required for cross pair")
    return base_val * quote_to_account_rate


def compute_position_size_lots(
    *,
    equity: Decimal,
    risk_pct: Decimal,
    sl_pips: Decimal,
    pip_value_per_std_lot: Decimal,
    lot_step: Decimal,
    min_lot: Decimal,
    max_lot: Decimal,
    volatility_scale: Decimal = Decimal("1.0"),
    expected_slippage_pips: Decimal = Decimal("0.5"),
    round_trip_commission_per_lot: Decimal = Decimal("7.0"),
) -> Decimal:
    """Compute position size using exact ROUND_FLOOR. Never rounds up above risk budget."""
    equity = _require_decimal(equity, "equity")
    risk_pct = _require_decimal(risk_pct, "risk_pct")
    sl_pips = _require_decimal(sl_pips, "sl_pips")
    pip_value_per_std_lot = _require_decimal(pip_value_per_std_lot, "pip_value_per_std_lot")
    lot_step = _require_decimal(lot_step, "lot_step")
    min_lot = _require_decimal(min_lot, "min_lot")
    max_lot = _require_decimal(max_lot, "max_lot")
    volatility_scale = _require_decimal(volatility_scale, "volatility_scale")

    if equity <= 0 or risk_pct <= 0 or sl_pips <= 0 or pip_value_per_std_lot <= 0:
        return Decimal("0")
    if volatility_scale <= 0 or lot_step <= 0:
        return Decimal("0")

    risk_budget = equity * (risk_pct / Decimal("100")) * volatility_scale
    loss_per_std_lot = (
        sl_pips + expected_slippage_pips
    ) * pip_value_per_std_lot + round_trip_commission_per_lot
    if loss_per_std_lot <= 0:
        return Decimal("0")

    raw_lots = min(risk_budget / loss_per_std_lot, max_lot)
    steps = (raw_lots / lot_step).to_integral_value(rounding=ROUND_FLOOR)
    floored = steps * lot_step
    if floored < min_lot:
        return Decimal("0")
    return floored
