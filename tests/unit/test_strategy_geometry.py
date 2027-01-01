"""Unit tests for ATR and S/R SL/TP geometry helper for 5-digit and JPY pairs."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.analysis import SupportResistanceZone
from app.domain.enums import Side, Timeframe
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


def _usdjpy() -> InstrumentDTO:
    return InstrumentDTO(
        symbol="USDJPY",
        display_symbol="USD/JPY",
        broker_symbol="USDJPY",
        base_ccy="USD",
        quote_ccy="JPY",
        pip_size=Decimal("0.01"),
        price_digits=3,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )


@pytest.mark.unit
def test_compute_sl_tp_snaps_to_sr_and_respects_5_digit_and_jpy_precision() -> None:
    eu = _eurusd()
    sr = [
        SupportResistanceZone(
            zone_low=Decimal("1.08300"),
            zone_high=Decimal("1.08330"),
            zone_type="support",
            touches=3,
            strength=0.8,
            timeframe=Timeframe.M15,
        )
    ]
    sl, tp = compute_sl_tp(
        side=Side.BUY,
        entry_price=Decimal("1.08500"),
        instrument=eu,
        atr_price=Decimal("0.00120"),
        sr_zones=sr,
    )
    assert sl == Decimal("1.08280")
    assert tp >= Decimal("1.08940")

    uj = _usdjpy()
    sl_jpy, tp_jpy = compute_sl_tp(
        side=Side.SELL,
        entry_price=Decimal("150.500"),
        instrument=uj,
        atr_price=Decimal("0.200"),
    )
    assert sl_jpy > Decimal("150.500")
    assert tp_jpy < Decimal("150.500")
    assert (sl_jpy - Decimal("150.500")) >= Decimal("0.150")
    assert (Decimal("150.500") - tp_jpy) >= Decimal("0.600")
