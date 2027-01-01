"""Unit test validating config/pairs.yaml instrument specs and symbol patterns."""

from __future__ import annotations

from pathlib import Path

from app.market_data.store import load_instruments_from_yaml


def test_pairs_yaml_loads_valid_phase1_instruments() -> None:
    instruments = load_instruments_from_yaml(Path("config/pairs.yaml"))
    assert len(instruments) == 3
    by_sym = {i.symbol: i for i in instruments}
    assert set(by_sym.keys()) == {"EURUSD", "GBPUSD", "USDJPY"}
    assert by_sym["EURUSD"].price_digits == 5
    assert by_sym["USDJPY"].price_digits == 3
    for inst in instruments:
        assert inst.min_lot <= inst.max_lot
        assert inst.lot_step > 0
        assert inst.max_spread_pips > 0
