"""ATR and Support/Resistance SL/TP geometry helper (pure Decimal precision)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from app.domain.analysis import SupportResistanceZone
from app.domain.enums import Side
from app.domain.market import InstrumentDTO


def _quantize_price(value: Decimal, digits: int) -> Decimal:
    step = Decimal("10") ** (-digits)
    return value.quantize(step, rounding=ROUND_HALF_UP)


def compute_sl_tp(
    *,
    side: Side,
    entry_price: Decimal,
    instrument: InstrumentDTO,
    atr_price: Decimal | None = None,
    sr_zones: list[SupportResistanceZone] | None = None,
    sl_atr_mult: Decimal = Decimal("1.5"),
    tp_atr_mult: Decimal = Decimal("3.0"),
    min_sl_pips: Decimal = Decimal("15.0"),
    max_sl_pips: Decimal = Decimal("100.0"),
    min_gross_rr: Decimal = Decimal("2.0"),
) -> tuple[Decimal, Decimal]:
    """Compute bounded SL/TP levels snapped to ATR and nearby S/R zones."""
    pip = instrument.pip_size
    if atr_price is not None and atr_price > 0:
        raw_sl_dist = atr_price * sl_atr_mult
        raw_tp_dist = atr_price * tp_atr_mult
    else:
        raw_sl_dist = Decimal("25.0") * pip
        raw_tp_dist = Decimal("50.0") * pip

    min_sl_dist = min_sl_pips * pip
    max_sl_dist = max_sl_pips * pip
    sl_dist = min(max(raw_sl_dist, min_sl_dist), max_sl_dist)
    tp_dist = max(raw_tp_dist, sl_dist * min_gross_rr)

    if side == Side.BUY:
        sl = entry_price - sl_dist
        tp = entry_price + tp_dist
        if sr_zones:
            supports = [
                z for z in sr_zones if z.zone_type == "support" and z.zone_high < entry_price
            ]
            if supports:
                nearest = max(supports, key=lambda z: z.zone_high)
                candidate_sl = nearest.zone_low - (Decimal("2") * pip)
                cand_dist = entry_price - candidate_sl
                if min_sl_dist <= cand_dist <= max_sl_dist:
                    sl = candidate_sl
                    sl_dist = cand_dist
                    tp = entry_price + max(tp_dist, sl_dist * min_gross_rr)
    else:
        sl = entry_price + sl_dist
        tp = entry_price - tp_dist
        if sr_zones:
            resistances = [
                z for z in sr_zones if z.zone_type == "resistance" and z.zone_low > entry_price
            ]
            if resistances:
                nearest = min(resistances, key=lambda z: z.zone_low)
                candidate_sl = nearest.zone_high + (Decimal("2") * pip)
                cand_dist = candidate_sl - entry_price
                if min_sl_dist <= cand_dist <= max_sl_dist:
                    sl = candidate_sl
                    sl_dist = cand_dist
                    tp = entry_price - max(tp_dist, sl_dist * min_gross_rr)

    if sl <= 0:
        sl = max(pip, entry_price - min_sl_dist)
    if tp <= 0:
        tp = max(pip, entry_price - max(tp_dist, min_sl_dist * min_gross_rr))

    return (
        _quantize_price(sl, instrument.price_digits),
        _quantize_price(tp, instrument.price_digits),
    )
