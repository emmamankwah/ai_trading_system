"""Property invariants for ATR/SR stop-loss and take-profit geometry bounds."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.enums import Side
from app.domain.market import InstrumentDTO
from app.strategies.geometry import compute_sl_tp


def _eurusd() -> InstrumentDTO:
    return InstrumentDTO(
        symbol="EURUSD",
        display_symbol="EUR/USD",
        broker_symbol="EURUSD",
        base_ccy="EUR",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )


@pytest.mark.parametrize("side", [Side.BUY, Side.SELL])
@pytest.mark.parametrize("atr_str", ["0.0001", "0.0006", "0.0020", "0.0150"])
def test_sl_tp_side_ordering_and_minimum_rr(side: Side, atr_str: str) -> None:
    inst = _eurusd()
    entry = Decimal("1.10809")
    sl, tp = compute_sl_tp(
        side=side,
        entry_price=entry,
        instrument=inst,
        atr_price=Decimal(atr_str),
        min_sl_pips=Decimal("15.0"),
        max_sl_pips=Decimal("100.0"),
        min_gross_rr=Decimal("2.0"),
    )
    assert sl > 0 and tp > 0
    if side == Side.BUY:
        assert sl < entry < tp
        sl_dist = entry - sl
        tp_dist = tp - entry
    else:
        assert tp < entry < sl
        sl_dist = sl - entry
        tp_dist = entry - tp

    tick = Decimal("10") ** (-inst.price_digits)
    assert Decimal("15.0") * inst.pip_size <= sl_dist <= Decimal("100.0") * inst.pip_size
    assert tp_dist >= sl_dist * Decimal("2.0") - tick
